from django.contrib import admin
from django.urls import path, include
from django.views.generic import RedirectView

urlpatterns = [
    path("admin/", admin.site.urls),
    path("accounts/login/", RedirectView.as_view(pattern_name="login_mahasiswa", permanent=False)),
    path("accounts/", include("django.contrib.auth.urls")),
    path("", include("akademik.urls")),
]
