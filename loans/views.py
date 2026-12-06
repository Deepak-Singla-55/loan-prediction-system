import json
import logging
from uuid import uuid4

from django.conf import settings
from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import UserCreationForm
from django.core.exceptions import PermissionDenied
from django.core.paginator import Paginator
from django.db import IntegrityError, transaction
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods

from .access import applications_for
from .analytics import analytics_context, filtered_applications
from .forms import ApplicationFilters, HistoryFilters, LoanApplicationForm, SubmissionForm
from .models import LoanApplication
from .predict import refresh_prediction

logger = logging.getLogger(__name__)
DISCLAIMER = "This educational ML estimate is neither a guaranteed approval nor a real-world credit assessment."

CATEGORY_DETAILS = {
    "personal": ("â—ˆ", "Plan for personal expenses, from home improvements to unexpected costs."),
    "home": ("âŒ‚", "Explore financing for buying or building a home."),
    "gold": ("â—‡", "Explore borrowing against pledged gold assets."),
    "education": ("â–¤", "Plan for tuition, books and other education expenses."),
    "vehicle": ("â–±", "Estimate financing for a car or other vehicle."),
    "business": ("â–¥", "Plan for business expenses, equipment or working capital."),
    "property": ("â–¦", "Explore financing secured against an existing property."),
    "other": ("âŠ•", "Use a general category for other financing needs."),
}


def home(request):
    categories = [(key, label, *CATEGORY_DETAILS[key]) for key, label in LoanApplication.LoanType.choices]
    return render(request, "home.html", {"categories": categories})


@require_http_methods(["GET", "POST"])
def register(request):
    if request.user.is_authenticated:
        return redirect("profile")
    form = UserCreationForm(request.POST if request.method == "POST" else None)
    if request.method == "POST" and form.is_valid():
        login(request, form.save())
        messages.success(request, "Your account is ready.")
        return redirect("profile")
    return render(request, "registration/form.html", {"form": form, "heading": "Create an account", "action": "Register"})


@login_required
@never_cache
def profile(request):
    return render(request, "registration/profile.html")


def _save_application(form, user):
    application = form.save(commit=False)
    refresh_prediction(application, form.changed_data)
    if not application._state.adding:
        application.save()
        return application

    application.owner = user
    application.submission_token = form.cleaned_data["submission_token"]
    try:
        with transaction.atomic():
            application.save()
    except IntegrityError:
        existing = LoanApplication.objects.filter(owner=user, submission_token=application.submission_token).first()
        if existing:
            return existing
        form.add_error(None, "The submission could not be saved. Please reload and try again.")
        return None
    return application


@login_required
@never_cache
@require_http_methods(["GET", "POST"])
def apply_loan(request):
    category = request.GET.get("loan_type")
    initial = {"submission_token": uuid4()}
    if category in LoanApplication.LoanType.values:
        initial["loan_type"] = category
    form = SubmissionForm(request.POST if request.method == "POST" else None, initial=initial)
    if request.method == "POST" and form.is_valid():
        application = _save_application(form, request.user)
        if application:
            messages.success(request, "Application saved.")
            if application.prediction == LoanApplication.Status.PENDING:
                messages.warning(request, "The model estimate is temporarily unavailable.")
            return redirect("prediction_result", pk=application.pk)
    return render(request, "apply_loan.html", {"form": form, "heading": "Check loan eligibility", "button": "Submit application"})


@login_required
@never_cache
def all_applications(request):
    form = HistoryFilters(request.GET)
    queryset = filtered_applications(applications_for(request.user), form)
    query = form.cleaned_data.get("q") if form.is_valid() else None
    if query:
        lookup = Q(applicant_name__icontains=query)
        if query.isascii() and query.isdecimal() and len(query) <= 18:
            lookup |= Q(pk=int(query))
        queryset = queryset.filter(lookup)
    order = {"oldest": "date_applied", "name": "applicant_name", "amount": "-loan_amount"}
    page = Paginator(queryset.order_by(order.get(form.cleaned_data.get("sort"), "-date_applied"), "-pk"), 15)
    return render(request, "all_applications.html", {"page_obj": page.get_page(request.GET.get("page")), "filters": form})


@login_required
@never_cache
def prediction_result(request, pk):
    application = get_object_or_404(applications_for(request.user), pk=pk)
    return render(request, "result.html", {"application": application, "disclaimer": DISCLAIMER})


@login_required
@never_cache
@require_http_methods(["GET", "POST"])
@transaction.atomic
def edit_application(request, pk):
    queryset = applications_for(request.user)
    if request.method == 'POST':
        queryset = queryset.select_for_update()
    application = get_object_or_404(queryset, pk=pk)
    form = LoanApplicationForm(request.POST if request.method == "POST" else None, instance=application)
    if request.method == "POST" and form.is_valid():
        _save_application(form, request.user)
        messages.success(request, "Application updated.")
        return redirect("prediction_result", pk=pk)
    return render(request, "apply_loan.html", {"form": form, "heading": "Edit application", "button": "Save changes"})


@login_required
@never_cache
@require_http_methods(["GET", "POST"])
def delete_application(request, pk):
    application = get_object_or_404(applications_for(request.user), pk=pk)
    if request.method == "POST":
        application.delete()
        messages.success(request, "Application deleted.")
        return redirect("all_applications")
    return render(request, "confirm_delete.html", {"application": application})


@login_required
@never_cache
@require_http_methods(["GET", "HEAD"])
def download_report(request, pk):
    from .reports import application_report

    application = get_object_or_404(applications_for(request.user), pk=pk)
    return application_report(application, DISCLAIMER)


def emi(request):
    return render(request, "emi.html")


@login_required
@never_cache
def analytics(request):
    if not request.user.is_staff:
        raise PermissionDenied
    form = ApplicationFilters(request.GET)
    context = analytics_context(filtered_applications(applications_for(request.user), form))
    return render(request, "analytics.html", {"filters": form, **context})


def performance(request):
    try:
        path = settings.BASE_DIR / "ml_model" / "metrics.json"
        metrics = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        metrics = None
    except (OSError, ValueError):
        logger.exception("Could not read saved ML metrics")
        metrics = None
    charts = []
    if metrics:
        models = metrics["models"]
        charts = [
            {"title": "Model comparison Â· test F1 (%)", "labels": list(models),
             "values": [100 * entry["f1"] for entry in models.values()]},
            {"title": "Random Forest feature importance (%)", "kind": "horizontal",
             "labels": list(metrics["feature_importance"]),
             "values": [100 * value for value in metrics["feature_importance"].values()]},
            {"title": "ROC Â· false positive rate vs. true positive rate", "kind": "line",
             "series": [{"label": name, "points": entry["roc"]} for name, entry in models.items()]},
        ]
    return render(request, "performance.html", {"metrics": metrics, "charts": charts})


def error_403(request, exception):
    return render(request, "403.html", {"detail": "This page requires additional permissions."}, status=403)


def csrf_failure(request, reason=""):
    return render(request, "403.html", {"detail": "Reload the page and submit the form again."}, status=403)


def error_404(request, exception):
    return render(request, "404.html", status=404)


def error_500(request):
    return render(request, "500.html", status=500)

