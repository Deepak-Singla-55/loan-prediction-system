from django import forms

from .models import LoanApplication

APPLICATION_SECTIONS = (
    ("Personal Information", ("applicant_name", "no_of_dependents", "education")),
    ("Loan Requirements", ("loan_type", "loan_amount", "loan_term")),
    ("Income and Employment Information", ("income_annum", "self_employed")),
    ("Credit Information", ("cibil_score",)),
    ("Financial Assets", ("residential_assets_value", "commercial_assets_value", "luxury_assets_value", "bank_asset_value")),
)
APPLICATION_FIELDS = tuple(field for _, fields in APPLICATION_SECTIONS for field in fields)


class LoanApplicationForm(forms.ModelForm):
    class Meta:
        model = LoanApplication
        fields = APPLICATION_FIELDS
        widgets = {
            "applicant_name": forms.TextInput(attrs={"autocomplete": "name", "placeholder": "Full name"}),
            "income_annum": forms.NumberInput(attrs={"placeholder": "e.g. 1200000"}),
            "loan_amount": forms.NumberInput(attrs={"placeholder": "e.g. 2500000"}),
        }

    @property
    def sections(self):
        return [(title, [self[field] for field in fields]) for title, fields in APPLICATION_SECTIONS]


class SubmissionForm(LoanApplicationForm):
    submission_token = forms.UUIDField(widget=forms.HiddenInput)


class ApplicationFilters(forms.Form):
    loan_type = forms.ChoiceField(choices=[("", "All categories"), *LoanApplication.LoanType.choices], required=False)
    status = forms.ChoiceField(choices=[("", "All statuses"), *LoanApplication.Status.choices], required=False)
    start = forms.DateField(required=False, label="From date", widget=forms.DateInput(attrs={"type": "date"}))
    end = forms.DateField(required=False, label="To date", widget=forms.DateInput(attrs={"type": "date"}))

    def clean(self):
        data = super().clean()
        if data.get("start") and data.get("end") and data["start"] > data["end"]:
            self.add_error("end", "Choose an end date on or after the start date.")
        return data


class HistoryFilters(ApplicationFilters):
    q = forms.CharField(max_length=100, required=False, label="Applicant name or ID")
    sort = forms.ChoiceField(required=False, choices=[
        ("", "Newest first"), ("oldest", "Oldest first"), ("name", "Applicant name"),
        ("amount", "Largest amount"),
    ])

