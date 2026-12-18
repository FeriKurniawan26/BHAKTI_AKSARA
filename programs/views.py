
import logging
from functools import wraps

from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.db.models.deletion import ProtectedError

from .models import Program
from .forms import ProgramForm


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
    Membatasi akses pengelolaan program hanya untuk Admin.
    Pengguna biasa tidak dapat mengelola program.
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


@admin_required
def program_list(request):
    """
    Menampilkan daftar program dengan filter tahun dan status.
    """

    programs = Program.objects.all().order_by(
        "-year",
        "-created_at"
    )

    selected_year = request.GET.get("year", "").strip()
    selected_status = request.GET.get("status", "").strip()

    # Filter berdasarkan tahun pelaksanaan.
    if selected_year.isdigit():
        programs = programs.filter(
            year=int(selected_year)
        )

    # Validasi pilihan status.
    valid_statuses = [
        choice[0] for choice in Program.STATUS_CHOICES
    ]

    # Filter berdasarkan status program.
    if selected_status in valid_statuses:
        programs = programs.filter(
            status=selected_status
        )
    else:
        selected_status = ""

    # Mengambil daftar tahun untuk pilihan filter.
    years = (
        Program.objects
        .order_by("-year")
        .values_list("year", flat=True)
        .distinct()
    )

    context = {
        "programs": programs,
        "total_programs": Program.objects.count(),
        "years": years,
        "selected_year": selected_year,
        "selected_status": selected_status,
    }

    return render(
        request,
        "programs/program_list.html",
        context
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
