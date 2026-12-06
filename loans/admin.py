from django.contrib import admin

from .models import LoanApplication
from .predict import refresh_prediction

admin.site.site_header = "Loan Prediction and Analysis System"
admin.site.site_title = "Loan Administration"


@admin.register(LoanApplication)
class LoanApplicationAdmin(admin.ModelAdmin):
    list_display = ("id", "applicant_name", "owner", "loan_type", "loan_amount", "prediction", "date_applied")
    list_filter = ("loan_type", "prediction", "date_applied")
    search_fields = ("applicant_name", "owner__username", "=id")
    readonly_fields = ("prediction", "approval_probability", "date_applied")
    list_select_related = ("owner",)

    def save_model(self, request, obj, form, change):
        refresh_prediction(obj, form.changed_data)
        super().save_model(request, obj, form, change)

