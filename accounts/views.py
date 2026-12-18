
from django.shortcuts import render, redirect
from django.contrib import messages
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import AuthenticationForm
from django.views.decorators.http import require_POST
from django.utils.http import url_has_allowed_host_and_scheme

from articles.models import Article
from .forms import RegisterForm


def is_admin(user):
    """
    Memeriksa apakah pengguna memiliki hak Administrator.

    Hanya pengguna dengan status staff atau superuser
    yang dianggap sebagai administrator.
    """

    return user.is_authenticated and (
        user.is_staff or user.is_superuser
    )


def register_view(request):
    """
    Registrasi pengguna baru.

    Semua akun yang mendaftar secara mandiri
    otomatis menjadi pengguna biasa, bukan administrator.
    """

    if request.user.is_authenticated:
        return redirect("accounts:dashboard")

    if request.method == "POST":
        form = RegisterForm(request.POST)

        if form.is_valid():
            user = form.save(commit=False)

            # Pengamanan hak akses pengguna
            user.is_staff = False
            user.is_superuser = False
            user.is_active = True

            user.save()

            # Login otomatis setelah registrasi
            login(request, user)

            messages.success(
                request,
                "Registrasi berhasil. Selamat datang di BHAKTI AKSARA!"
            )

            return redirect("accounts:dashboard")

        messages.error(
            request,
            "Registrasi gagal. Silakan periksa kembali data Anda."
        )

    else:
        form = RegisterForm()

    context = {
        "form": form,
    }

    return render(
        request,
        "accounts/register.html",
        context
    )


def login_view(request):
    """
    Login pengguna menggunakan username dan password.
    """

    if request.user.is_authenticated:
        return redirect("accounts:dashboard")

    next_url = request.GET.get("next", "")

    if request.method == "POST":

        form = AuthenticationForm(
            request,
            data=request.POST
        )

        next_url = request.POST.get("next", next_url)

        if form.is_valid():

            user = form.get_user()

            login(request, user)

            messages.success(
                request,
                f"Selamat datang, {user.username}!"
            )

            # Validasi tujuan pengalihan
            if next_url and url_has_allowed_host_and_scheme(
                url=next_url,
                allowed_hosts={request.get_host()},
                require_https=request.is_secure(),
            ):
                return redirect(next_url)

            return redirect("accounts:dashboard")

        messages.error(
            request,
            "Username atau password salah."
        )

    else:
        form = AuthenticationForm(request)

    context = {
        "form": form,
        "next": next_url,
    }

    return render(
        request,
        "accounts/login.html",
        context
    )


@login_required
@require_POST
def logout_view(request):
    """
    Logout hanya dapat dilakukan melalui metode POST.
    """

    logout(request)

    messages.success(
        request,
        "Anda berhasil keluar dari akun."
    )

    return redirect("accounts:login")


@login_required
def dashboard_view(request):
    """
    Dashboard pengguna BHAKTI AKSARA.

    Administrator dapat melihat seluruh artikel.

    Pengguna biasa hanya dapat melihat artikel
    yang dibuat menggunakan akunnya sendiri.
    """

    user = request.user

    admin_status = is_admin(user)

    # Pengambilan data artikel berdasarkan hak akses
    if admin_status:

        articles = Article.objects.select_related(
            "category",
            "author"
        ).all().order_by("-created_at")

    else:

        articles = Article.objects.filter(
            author=user
        ).select_related(
            "category",
            "author"
        ).order_by("-created_at")

    context = {
        "user": user,
        "articles": articles,
        "total_articles": articles.count(),
        "is_admin": admin_status,
    }

    return render(
        request,
        "accounts/dashboard.html",
        context
    )
