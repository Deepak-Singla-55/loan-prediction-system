from django.contrib.auth import views as auth
from django.urls import path

from . import views
from .api import ApplicationDetailAPI, ApplicationListAPI

urlpatterns = [
    path("", views.home, name="home"),
    path("apply/", views.apply_loan, name="apply_loan"),
    path("applications/", views.all_applications, name="all_applications"),
    path("applications/<int:pk>/", views.prediction_result, name="prediction_result"),
    path("applications/<int:pk>/edit/", views.edit_application, name="edit_application"),
    path("applications/<int:pk>/delete/", views.delete_application, name="delete_application"),
    path("applications/<int:pk>/report/", views.download_report, name="download_report"),
    path("emi/", views.emi, name="emi"),
    path("analytics/", views.analytics, name="analytics"),
    path("model-performance/", views.performance, name="performance"),
    path("accounts/register/", views.register, name="register"),
    path("accounts/login/", auth.LoginView.as_view(), name="login"),
    path("accounts/logout/", auth.LogoutView.as_view(), name="logout"),
    path("accounts/profile/", views.profile, name="profile"),
    path("accounts/password/change/", auth.PasswordChangeView.as_view(
        template_name="registration/form.html", success_url="/accounts/profile/",
        extra_context={"heading": "Change password", "action": "Update password"},
    ), name="password_change"),
    path("api/loans/", ApplicationListAPI.as_view(), name="loan_api"),
    path("api/loans/<int:pk>/", ApplicationDetailAPI.as_view(), name="loan_detail_api"),
]

