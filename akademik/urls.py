from django.urls import path
from django.contrib.auth.views import LoginView

from .views import (
    dashboard_redirect,
    logout_view,
    landing,
    dashboard_mahasiswa,
    krs_saya,
    krs_hapus_item,
    khs_saya,
    khs_print,
    dashboard_dosen,
    dosen_kelas_saya,
    dosen_input_nilai,
)

urlpatterns = [
    path("", landing, name="landing"),
    path("dashboard/", dashboard_redirect, name="dashboard_redirect"),
    path("logout/", logout_view, name="logout"),

    # Login per role
    path(
        "login/dosen/",
        LoginView.as_view(
            template_name="registration/login_dosen.html",
            extra_context={"next_default": "/dosen/"},
        ),
        name="login_dosen",
    ),
    path(
        "login/mahasiswa/",
        LoginView.as_view(
            template_name="registration/login_mahasiswa.html",
            extra_context={"next_default": "/mhs/"},
        ),
        name="login_mahasiswa",
    ),

    # Mahasiswa
    path("mhs/", dashboard_mahasiswa, name="dashboard_mahasiswa"),
    path("krs/", krs_saya, name="krs_saya"),
    path("krs/hapus/<int:item_id>/", krs_hapus_item, name="krs_hapus_item"),
    path("khs/", khs_saya, name="khs_saya"),
    path("khs/print/", khs_print, name="khs_print"),

    # Dosen
    path("dosen/", dashboard_dosen, name="dashboard_dosen"),
    path("dosen/kelas/", dosen_kelas_saya, name="dosen_kelas_saya"),
    path("dosen/kelas/<int:kelas_id>/nilai/", dosen_input_nilai, name="dosen_input_nilai"),
]
