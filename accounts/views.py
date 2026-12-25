
from django.contrib import messages
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import AuthenticationForm
from dfrom django.shortcuts import render, redirectjango.views.decorators.http import require_POST
from django.utils.http import url_has_allowed_host_and_scheme
from django.db.models import Sum, Count

from articles.models import Article
from programs.models import Program, Activity
from donations.models import Donation
from gallery.models import Gallery
from contacts.models import ContactMessage

from .forms import RegisterForm


def is_admin(user):
    """
    Memeriksa apakah pengguna memiliki hak Administrator.
    """
    return user.is_authenticated and (
        user.is_staff or user.is_superuser
    )


def register_view(request):
    """
    Registrasi pengguna baru.
    """

    if request.user.is_authenticated:
        return redirect("accounts:dashboard")

    if request.method == "POST":
        form = RegisterForm(request.POST)

        if form.is_valid():
            user = form.save(commit=False)

            user.is_staff = False
            user.is_superuser = False
            user.is_active = True

            user.save()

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
    Logout hanya melalui metode POST.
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
    Dashboard pengguna dan statistik administrator
    BHAKTI AKSARA.
    """

    user = request.user
    admin_status = is_admin(user)

    # ==========================================
    # DATA ARTIKEL BERDASARKAN HAK AKSES
    # ==========================================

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

    # ==========================================
    # STATISTIK ADMINISTRATOR
    # ==========================================

    if admin_status:

        # --------------------------------------
        # 1. STATISTIK ARTIKEL
        # --------------------------------------

        context.update({
            "admin_total_articles": Article.objects.count(),

            "published_articles": Article.objects.filter(
                status="published"
            ).count(),

            "draft_articles": Article.objects.filter(
                status="draft"
            ).count(),
        })

        # --------------------------------------
        # 2. STATISTIK PROGRAM
        # --------------------------------------

        context.update({
            "total_programs": Program.objects.count(),

            "planned_programs": Program.objects.filter(
                status="planned"
            ).count(),

            "ongoing_programs": Program.objects.filter(
                status="ongoing"
            ).count(),

            "completed_programs": Program.objects.filter(
                status="completed"
            ).count(),

            "total_activities": Activity.objects.count(),
        })

        # --------------------------------------
        # 3. STATISTIK DONASI
        # --------------------------------------

        donation_summary = Donation.objects.aggregate(
            total_amount=Sum("amount"),
            total_transactions=Count("id"),
        )

        context.update({
            "total_donations": donation_summary["total_amount"] or 0,

            "total_transactions": donation_summary[
                "total_transactions"
            ],

            "verified_donations": Donation.objects.filter(
                status="verified"
            ).count(),

            "received_donations": Donation.objects.filter(
                status="received"
            ).count(),
        })

        # --------------------------------------
        # 4. STATISTIK GALERI
        # --------------------------------------

        context.update({
            "total_gallery": Gallery.objects.count(),

            "gallery_with_activity": Gallery.objects.filter(
                activity__isnull=False
            ).count(),

            "latest_gallery": Gallery.objects.all()[:5],
        })

        # --------------------------------------
        # 5. STATISTIK PESAN KONTAK
        # --------------------------------------

        context.update({
            "total_messages": ContactMessage.objects.count(),

            "unread_messages": ContactMessage.objects.filter(
                is_read=False
            ).count(),

            "read_messages": ContactMessage.objects.filter(
                is_read=True
            ).count(),
        })

        # --------------------------------------
        # 6. DATA TERBARU
        # --------------------------------------

        context.update({
            "latest_programs": Program.objects.all()[:5],

            "latest_messages": ContactMessage.objects.all()[:5],
        })

    return render(
        request,
        "accounts/dashboard.html",
        context
    )
