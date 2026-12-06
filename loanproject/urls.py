from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path("admin/", admin.site.urls),
    path("", include("loans.urls")),
]

handler403 = "loans.views.error_403"
handler404 = "loans.views.error_404"
handler500 = "loans.views.error_500"
