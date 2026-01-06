from functools import wraps

from django.contrib.auth import logout
from django.shortcuts import redirect, render, get_object_or_404
from django.urls import reverse

from accounts.models import Mahasiswa, Dosen
from akademik.models import Semester


def get_semester_aktif():
    return Semester.objects.filter(aktif=True).first()


def get_mahasiswa(request):
    if not hasattr(request.user, "mahasiswa"):
        return None
    return get_object_or_404(Mahasiswa, user=request.user)


def get_dosen(request):
    if not hasattr(request.user, "dosen"):
        return None
    return get_object_or_404(Dosen, user=request.user)


def require_role(role_name):
    def decorator(view_func):
        @wraps(view_func)
        def _wrapped(request, *args, **kwargs):
            if not request.user.is_authenticated:
                login_url = reverse("login")
                return redirect(f"{login_url}?next={request.path}")

            if role_name == "mahasiswa" and not hasattr(request.user, "mahasiswa"):
                return render(request, "shared/error_403.html", status=403)
            if role_name == "dosen" and not hasattr(request.user, "dosen"):
                return render(request, "shared/error_403.html", status=403)

            return view_func(request, *args, **kwargs)

        return _wrapped

    return decorator


def dashboard_redirect(request):
    if not request.user.is_authenticated:
        return redirect("login")

    if hasattr(request.user, "dosen"):
        return redirect("dashboard_dosen")
    if hasattr(request.user, "mahasiswa"):
        return redirect("dashboard_mahasiswa")

    return redirect("/admin/")


def logout_view(request):
    # tentukan redirect target sebelum logout
    target = "login_mahasiswa"
    if hasattr(request.user, "dosen"):
        target = "login_dosen"
    elif hasattr(request.user, "mahasiswa"):
        target = "login_mahasiswa"

    logout(request)
    try:
        return redirect(target)
    except Exception:
        return redirect("dashboard_redirect")


def landing(request):
    return render(request, "shared/landing.html")


def konversi_nilai(angka: float):
    if angka >= 85:
        return ("A", 4.0)
    if angka >= 75:
        return ("B", 3.0)
    if angka >= 65:
        return ("C", 2.0)
    if angka >= 50:
        return ("D", 1.0)
    return ("E", 0.0)
