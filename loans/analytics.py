from collections import Counter

from django.db.models import Avg, Count, Q, Sum
from django.db.models.functions import TruncMonth

from .models import LoanApplication


def filtered_applications(queryset, form):
    if not form.is_valid():
        return queryset.none()
    filters = {
        "loan_type": "loan_type", "status": "prediction",
        "start": "date_applied__date__gte", "end": "date_applied__date__lte",
    }
    return queryset.filter(**{
        lookup: form.cleaned_data[field] for field, lookup in filters.items() if form.cleaned_data.get(field)
    })


def histogram(rows, title, key, width, limit=None):
    buckets = Counter(
        min(int(row[key] / width), limit) if limit is not None else int(row[key] / width)
        for row in rows if row[key] is not None
    )
    bins = sorted(buckets)
    return {
        "title": title,
        "labels": [f"{index * width:g}–{(index + 1) * width:g}" for index in bins],
        "values": [buckets[index] for index in bins],
    }


def analytics_context(queryset):
    status = LoanApplication.Status
    summary = queryset.aggregate(
        total=Count("pk"), approved=Count("pk", filter=Q(prediction=status.APPROVED)),
        rejected=Count("pk", filter=Q(prediction=status.REJECTED)),
        pending=Count("pk", filter=Q(prediction=status.PENDING)),
        average_amount=Avg("loan_amount"), average_cibil=Avg("cibil_score"),
        total_amount=Sum("loan_amount", default=0),
    )
    decided = summary["approved"] + summary["rejected"]
    summary["approval_rate"] = 100 * summary["approved"] / decided if decided else None
    categories = list(queryset.values("loan_type").annotate(count=Count("pk"), average=Avg("loan_amount")).order_by("loan_type"))
    category_labels = [dict(LoanApplication.LoanType.choices).get(row["loan_type"], row["loan_type"]) for row in categories]
    months = list(queryset.annotate(month=TruncMonth("date_applied")).values("month").annotate(count=Count("pk")).order_by("month"))
    rows = list(queryset.values("cibil_score", "income_annum", "loan_amount", "approval_probability"))
    for row in rows:
        if row["approval_probability"] is not None:
            row["approval_probability"] *= 100
    # Fixed 50-point CIBIL and 10-point probability bins; income uses ten bins over the observed range.
    income_width = max(100000, (max((float(row["income_annum"]) for row in rows), default=0) / 10))
    charts = [
        {"title": "Approved vs. rejected predictions", "kind": "doughnut", "labels": ["Approved", "Rejected"],
         "values": [summary["approved"], summary["rejected"]]},
        {"title": "Applications by category", "labels": category_labels, "values": [row["count"] for row in categories]},
        {"title": "Monthly application trends", "labels": [row["month"].strftime("%b %Y") for row in months],
         "values": [row["count"] for row in months]},
        {"title": "Average requested amount by category (INR)", "labels": category_labels,
         "values": [float(row["average"]) for row in categories]},
        histogram(rows, "CIBIL score distribution", "cibil_score", 50, 17),
        histogram([{**row, "income_annum": float(row["income_annum"])} for row in rows],
                  "Annual income distribution (INR)", "income_annum", income_width),
        {"title": "Requested amount vs. income (INR)", "kind": "scatter",
         "series": [{"label": "Income vs. requested amount",
                     "points": [[float(row["income_annum"]), float(row["loan_amount"])] for row in rows]}]},
        histogram(rows, "Approval probability distribution (%)", "approval_probability", 10, 9),
    ]
    return {"summary": summary, "charts": charts}

