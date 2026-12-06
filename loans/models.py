from decimal import Decimal

from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models


class LoanApplication(models.Model):
    class LoanType(models.TextChoices):
        PERSONAL = "personal", "Personal Loan"
        HOME = "home", "Home Loan"
        GOLD = "gold", "Gold Loan"
        EDUCATION = "education", "Education Loan"
        VEHICLE = "vehicle", "Vehicle Loan"
        BUSINESS = "business", "Business Loan"
        PROPERTY = "property", "Loan Against Property"
        OTHER = "other", "Other Loan"

    class Status(models.TextChoices):
        PENDING = "Pending", "Pending"
        APPROVED = "Approved", "Approved"
        REJECTED = "Rejected", "Rejected"

    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL,
        related_name="loan_applications",
    )
    loan_type = models.CharField(max_length=16, choices=LoanType.choices, default=LoanType.OTHER)
    submission_token = models.UUIDField(null=True, unique=True, editable=False)
    applicant_name = models.CharField(max_length=100)
    no_of_dependents = models.PositiveIntegerField(default=0)
    education = models.CharField(
        max_length=20, choices=[("Graduate", "Graduate"), ("Not Graduate", "Not Graduate")],
        default="Graduate",
    )
    self_employed = models.CharField(max_length=3, choices=[("Yes", "Yes"), ("No", "No")], default="No")
    income_annum = models.DecimalField(
        max_digits=12, decimal_places=2, validators=[MinValueValidator(Decimal("0.01"))],
        verbose_name="annual income (INR)",
    )
    loan_amount = models.DecimalField(
        max_digits=12, decimal_places=2, validators=[MinValueValidator(Decimal("0.01"))],
        verbose_name="requested loan amount (INR)",
    )
    loan_term = models.PositiveIntegerField(
        default=2, validators=[MinValueValidator(1), MaxValueValidator(50)], verbose_name="loan tenure (years)",
        help_text="Enter whole years. The dataset contains terms from 2 to 20 years.",
    )
    cibil_score = models.PositiveIntegerField(
        default=300, validators=[MinValueValidator(300), MaxValueValidator(900)],
        verbose_name="CIBIL score", help_text="Enter a score from 300 to 900.",
    )
    residential_assets_value = models.DecimalField(
        max_digits=12, decimal_places=2, default=Decimal("0.00"),
        validators=[MinValueValidator(Decimal("0.00"))], verbose_name="residential assets (INR)",
    )
    commercial_assets_value = models.DecimalField(
        max_digits=12, decimal_places=2, default=Decimal("0.00"),
        validators=[MinValueValidator(Decimal("0.00"))], verbose_name="commercial assets (INR)",
    )
    luxury_assets_value = models.DecimalField(
        max_digits=12, decimal_places=2, default=Decimal("0.00"),
        validators=[MinValueValidator(Decimal("0.00"))], verbose_name="luxury assets (INR)",
    )
    bank_asset_value = models.DecimalField(
        max_digits=12, decimal_places=2, default=Decimal("0.00"),
        validators=[MinValueValidator(Decimal("0.00"))], verbose_name="bank assets (INR)",
    )
    prediction = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDING)
    approval_probability = models.FloatField(
        null=True, blank=True, validators=[MinValueValidator(0), MaxValueValidator(1)],
    )
    date_applied = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.applicant_name

    @property
    def approval_percent(self):
        if self.approval_probability is not None:
            return round(self.approval_probability * 100, 1)

