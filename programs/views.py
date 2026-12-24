import logging
from functools import wraps

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.core.paginator import Paginator
from django.db.models import Count, Q
from django.db.models.deletion import ProtectedError
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from gallery.models import Gallery

from .activity_forms import ActivityForm
from .forms import ProgramForm
from .models import Activity, Program


logger = logging.getLogger(__name__)


def is_admin(user):
    """
    Memeriksa apakah pengguna memiliki hak akses Admin.
    """
    return user.is_authenticated and (
        user.is_staff or user.is_superuser
    )


def admin_required(view_func):
    """
    Membatasi akses pengelolaan program & aktivitas hanya untuk Admin.
    Pengguna biasa tidak dapat mengelola program maupun aktivitas.
    """

    @login_required
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):

        if not is_admin(request.user):
            raise PermissionDenied(
                "Anda tidak memiliki izin untuk mengelola program."
            )

        return view_func(request, *args, **kwargs)

    return wrapper


def _filter_programs(request, queryset):
    """
    Helper bersama untuk pencarian, filter tahun, filter status,
    dan pengurutan daftar program.
    """
    search_query = request.GET.get("q", "").strip()
    selected_year = request.GET.get("year", "").strip()
    selected_status = request.GET.get("status", "").strip()
    selected_sort = request.GET.get("sort", "newest").strip()

    if search_query:
        queryset = queryset.filter(
            Q(name__icontains=search_query)
            | Q(description__icontains=search_query)
            | Q(target__icontains=search_query)
        )

    if selected_year.isdigit():
        year_int = int(selected_year)
        if 2000 <= year_int <= 2100:
            queryset = queryset.filter(year=year_int)
        else:
            selected_year = ""
    else:
        selected_year = ""

    valid_statuses = {choice[0] for choice in Program.STATUS_CHOICES}
    if selected_status in valid_statuses:
        queryset = queryset.filter(status=selected_status)
    else:
        selected_status = ""

    sort_options = {
        "newest": ("-year", "-created_at"),
        "oldest": ("year", "created_at"),
        "name": ("name", "-year"),
    }
    if selected_sort not in sort_options:
        selected_sort = "newest"

    queryset = queryset.order_by(*sort_options[selected_sort])

    query_params = request.GET.copy()
    query_params.pop("page", None)

    return queryset, {
        "search_query": search_query,
        "selected_year": selected_year,
        "selected_status": selected_status,
        "selected_sort": selected_sort,
        "query_string": query_params.urlencode(),
    }


def _get_program_summary():
    """
    Ringkasan statistik program dalam satu query agregasi.
    """
    return Program.objects.aggregate(
        total=Count("id"),
        planned=Count("id", filter=Q(status="planned")),
        ongoing=Count("id", filter=Q(status="ongoing")),
        completed=Count("id", filter=Q(status="completed")),
    )


# =========================================================
# KATALOG & DETAIL PROGRAM PUBLIK
# =========================================================

def program_public_list(request):
    """
    Halaman katalog program publik yang dapat diakses pengunjung tanpa login.
    Mendukung pencarian, filter tahun & status, pengurutan, dan pagination.
    """
    base_qs = Program.objects.annotate(
        activity_count=Count("activities", distinct=True),
        gallery_count=Count("activities__gallery_items", distinct=True),
    )

    filtered_programs, filter_ctx = _filter_programs(request, base_qs)

    paginator = Paginator(filtered_programs, 6)
    page_obj = paginator.get_page(request.GET.get("page"))

    years = (
        Program.objects
        .order_by("-year")
        .values_list("year", flat=True)
        .distinct()
    )

    context = {
        "programs": page_obj,
        "page_obj": page_obj,
        "filtered_count": paginator.count,
        "years": years,
        "status_choices": Program.STATUS_CHOICES,
        "status_summary": _get_program_summary(),
        "total_activities": Activity.objects.count(),
        "is_admin": is_admin(request.user),
        **filter_ctx,
    }

    return render(
        request,
        "programs/program_public_list.html",
        context,
    )


def program_detail(request, slug):
    """
    Halaman detail program publik lengkap dengan daftar aktivitas
    dan dokumentasi galeri yang terhubung dengan program tersebut.
    """
    program = get_object_or_404(
        Program.objects.annotate(
            activity_count=Count("activities", distinct=True),
            gallery_count=Count("activities__gallery_items", distinct=True),
        ),
        slug=slug,
    )

    activities = (
        program.activities
        .prefetch_related("gallery_items")
        .order_by("-date", "-created_at")
    )

    gallery_items = (
        Gallery.objects
        .filter(activity__program=program)
        .select_related("activity", "uploaded_by")
        .order_by("-year", "-created_at")
    )

    related_programs = (
        Program.objects
        .exclude(pk=program.pk)
        .annotate(activity_count=Count("activities", distinct=True))
        .order_by("-year", "-created_at")[:3]
    )

    context = {
        "program": program,
        "activities": activities,
        "gallery_items": gallery_items[:12],
        "total_gallery_count": program.gallery_count,
        "related_programs": related_programs,
        "is_admin": is_admin(request.user),
    }

    return render(
        request,
        "programs/program_detail.html",
        context,
    )


# =========================================================
# PENGELOLAAN PROGRAM (ADMIN)
# =========================================================

@admin_required
def program_list(request):
    """
    Menampilkan daftar pengelolaan program (Admin) dengan pencarian,
    filter tahun & status, serta pagination.
    """
    base_qs = Program.objects.annotate(
        activity_count=Count("activities", distinct=True),
    )

    filtered_programs, filter_ctx = _filter_programs(request, base_qs)

    paginator = Paginator(filtered_programs, 10)
    page_obj = paginator.get_page(request.GET.get("page"))

    years = (
        Program.objects
        .order_by("-year")
        .values_list("year", flat=True)
        .distinct()
    )

    status_summary = _get_program_summary()

    context = {
        "programs": page_obj,
        "page_obj": page_obj,
        "filtered_count": paginator.count,
        "total_programs": status_summary["total"],
        "status_summary": status_summary,
        "years": years,
        **filter_ctx,
    }

    return render(
        request,
        "programs/program_list.html",
        context,
    )


@admin_required
def program_create(request):
    """
    Menambahkan program baru.
    """

    if request.method == "POST":

        form = ProgramForm(
            request.POST,
            request.FILES
        )

        if form.is_valid():

            program = form.save()

            messages.success(
                request,
                f'Program "{program.name}" berhasil ditambahkan.'
            )

            return redirect("programs:list")

        messages.error(
            request,
            "Program gagal ditambahkan. Periksa kembali formulir."
        )

    else:
        form = ProgramForm()

    context = {
        "form": form,
        "page_title": "Tambah Program",
        "button_text": "Simpan Program",
    }

    return render(
        request,
        "programs/program_form.html",
        context
    )


@admin_required
def program_update(request, slug):
    """
    Memperbarui data program berdasarkan slug.
    """

    program = get_object_or_404(
        Program,
        slug=slug
    )

    if request.method == "POST":

        form = ProgramForm(
            request.POST,
            request.FILES,
            instance=program
        )

        if form.is_valid():

            updated_program = form.save()

            messages.success(
                request,
                f'Program "{updated_program.name}" berhasil diperbarui.'
            )

            return redirect("programs:list")

        messages.error(
            request,
            "Program gagal diperbarui. Periksa kembali formulir."
        )

    else:
        form = ProgramForm(
            instance=program
        )

    context = {
        "form": form,
        "program": program,
        "page_title": "Edit Program",
        "button_text": "Simpan Perubahan",
    }

    return render(
        request,
        "programs/program_form.html",
        context
    )


@admin_required
def program_delete(request, slug):
    """
    Menghapus program berdasarkan slug.
    Penghapusan hanya melalui metode POST.

    Program yang masih terhubung dengan data donasi
    tidak dapat dihapus untuk menjaga integritas data.
    """

    program = get_object_or_404(
        Program,
        slug=slug
    )

    if request.method == "POST":

        program_name = program.name

        try:
            program.delete()

            messages.success(
                request,
                f'Program "{program_name}" berhasil dihapus.'
            )

        except ProtectedError:
            messages.warning(
                request,
                (
                    f'Program "{program_name}" tidak dapat dihapus '
                    'karena masih terhubung dengan data donasi. '
                    'Periksa data donasi terlebih dahulu.'
                )
            )

        except Exception:
            logger.exception(
                "Terjadi kesalahan saat menghapus program: %s",
                program_name
            )

            messages.error(
                request,
                "Terjadi kesalahan saat menghapus program. "
                "Silakan coba kembali."
            )

        return redirect("programs:list")

    context = {
        "program": program,
    }

    return render(
        request,
        "programs/program_confirm_delete.html",
        context
    )


# =========================================================
# PENGELOLAAN AKTIVITAS (ADMIN - DI LUAR DJANGO ADMIN)
# =========================================================

@admin_required
def activity_list(request):
    """
    Menampilkan seluruh aktivitas dengan pencarian, filter program,
    filter tahun pelaksanaan, pengurutan, dan pagination.
    """
    activities = (
        Activity.objects
        .select_related("program")
        .annotate(gallery_count=Count("gallery_items", distinct=True))
    )

    program_options = list(
        Program.objects.order_by("-year", "name").only("name", "slug", "year")
    )
    valid_program_slugs = {item.slug for item in program_options}

    search_query = request.GET.get("q", "").strip()
    selected_program = request.GET.get("program", "").strip()
    selected_year = request.GET.get("year", "").strip()
    selected_sort = request.GET.get("sort", "newest").strip()

    if search_query:
        activities = activities.filter(
            Q(title__icontains=search_query)
            | Q(description__icontains=search_query)
            | Q(location__icontains=search_query)
            | Q(program__name__icontains=search_query)
        )

    if selected_program in valid_program_slugs:
        activities = activities.filter(program__slug=selected_program)
    else:
        selected_program = ""

    if selected_year.isdigit():
        year_int = int(selected_year)
        if 2000 <= year_int <= 2100:
            activities = activities.filter(date__year=year_int)
        else:
            selected_year = ""
    else:
        selected_year = ""

    sort_options = {
        "newest": ("-date", "-created_at"),
        "oldest": ("date", "created_at"),
        "title": ("title", "-date"),
    }
    if selected_sort not in sort_options:
        selected_sort = "newest"

    activities = activities.order_by(*sort_options[selected_sort])

    paginator = Paginator(activities, 10)
    page_obj = paginator.get_page(request.GET.get("page"))

    query_params = request.GET.copy()
    query_params.pop("page", None)

    years = [
        d.year for d in Activity.objects.dates("date", "year", order="DESC")
    ]

    current_year = timezone.localdate().year

    context = {
        "activities": page_obj,
        "page_obj": page_obj,
        "filtered_count": paginator.count,
        "total_activities": Activity.objects.count(),
        "this_year_activities": Activity.objects.filter(date__year=current_year).count(),
        "total_programs": len(program_options),
        "total_linked_photos": Gallery.objects.filter(activity__isnull=False).count(),
        "current_year": current_year,
        "program_options": program_options,
        "years": years,
        "search_query": search_query,
        "selected_program": selected_program,
        "selected_year": selected_year,
        "selected_sort": selected_sort,
        "query_string": query_params.urlencode(),
    }

    return render(
        request,
        "programs/activity_list.html",
        context,
    )


@admin_required
def activity_create(request):
    """
    Menambahkan aktivitas baru ke dalam suatu program.
    Mendukung query ?program=<slug> untuk memilih program secara otomatis.
    """
    if request.method == "POST":
        form = ActivityForm(request.POST)

        if form.is_valid():
            activity = form.save()
            messages.success(
                request,
                f'Aktivitas "{activity.title}" berhasil ditambahkan ke program "{activity.program.name}".',
            )
            return redirect("programs:activity_list")

        messages.error(
            request,
            "Aktivitas gagal ditambahkan. Periksa kembali formulir.",
        )
    else:
        initial = {}
        program_slug = request.GET.get("program", "").strip()
        if program_slug:
            preselected = Program.objects.filter(slug=program_slug).first()
            if preselected:
                initial["program"] = preselected
        form = ActivityForm(initial=initial)

    context = {
        "form": form,
        "page_title": "Tambah Aktivitas",
        "page_subtitle": "Catat rangkaian kegiatan baru di bawah program BHAKTI AKSARA.",
        "button_text": "Simpan Aktivitas",
    }

    return render(
        request,
        "programs/activity_form.html",
        context,
    )


@admin_required
def activity_update(request, pk):
    """
    Memperbarui data aktivitas berdasarkan ID.
    """
    activity = get_object_or_404(
        Activity.objects.select_related("program"),
        pk=pk,
    )

    if request.method == "POST":
        form = ActivityForm(request.POST, instance=activity)

        if form.is_valid():
            updated_activity = form.save()
            messages.success(
                request,
                f'Aktivitas "{updated_activity.title}" berhasil diperbarui.',
            )
            return redirect("programs:activity_list")

        messages.error(
            request,
            "Aktivitas gagal diperbarui. Periksa kembali formulir.",
        )
    else:
        form = ActivityForm(instance=activity)

    context = {
        "form": form,
        "activity": activity,
        "page_title": "Edit Aktivitas",
        "page_subtitle": f'Perbarui rincian pelaksanaan untuk "{activity.title}".',
        "button_text": "Simpan Perubahan",
    }

    return render(
        request,
        "programs/activity_form.html",
        context,
    )


@admin_required
def activity_delete(request, pk):
    """
    Menghapus aktivitas melalui konfirmasi GET lalu eksekusi POST.
    Foto galeri yang terhubung tetap aman (tautan aktivitas diset NULL).
    """
    activity = get_object_or_404(
        Activity.objects.select_related("program").annotate(
            gallery_count=Count("gallery_items", distinct=True)
        ),
        pk=pk,
    )

    if request.method == "POST":
        activity_title = activity.title
        gallery_count = activity.gallery_count

        try:
            activity.delete()
            if gallery_count > 0:
                messages.success(
                    request,
                    (
                        f'Aktivitas "{activity_title}" berhasil dihapus. '
                        f'{gallery_count} foto galeri tetap tersimpan tanpa tautan aktivitas.'
                    ),
                )
            else:
                messages.success(
                    request,
                    f'Aktivitas "{activity_title}" berhasil dihapus.',
                )
        except Exception:
            logger.exception(
                "Terjadi kesalahan saat menghapus aktivitas: %s",
                activity_title,
            )
            messages.error(
                request,
                "Terjadi kesalahan saat menghapus aktivitas. Silakan coba kembali.",
            )

        return redirect("programs:activity_list")

    context = {
        "activity": activity,
    }

    return render(
        request,
        "programs/activity_confirm_delete.html",
        context,
    )