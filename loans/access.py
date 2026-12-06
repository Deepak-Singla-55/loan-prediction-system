from .models import LoanApplication


def applications_for(user):
    if not user.is_authenticated:
        return LoanApplication.objects.none()
    if user.is_staff:
        return LoanApplication.objects.all()
    return LoanApplication.objects.filter(owner=user)

