import logging
from functools import wraps

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.core.paginator import Paginator
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render

from programs.models import Activity, Program

from .forms import GalleryForm
from .models import Gallery


logger = logging.getLogger(__name__)


# =========================================================
# HAK AKSES
# =========================================================

def is_admin(user):
    """
    Memeriksa apakah pengguna memiliki hak akses Admin.
    Hanya staff atau superuser yang dapat mengelola galeri.
    """

    return user.is_authenticated and (
        user.is_staff or user.is_superuser
    )


def admin_required(view_func):
    """
    Membatasi halaman pengelolaan galeri hanya untuk Admin.
    Pengunjung dan pengguna biasa tidak dapat mengakses CRUD.
    """

    @login_required
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):

        if not is_admin(request.user):
            raise PermissionDenied(
                "Anda tidak memiliki izin untuk mengelola galeri."
            )

        return view_func(request, *args, **kwargs)

    return wrapper


# =========================================================
# UTILITAS FILE GAMBAR & FILTER
# =========================================================

def delete_gallery_image(image_name, storage):
    """
    Menghapus file gambar dari media storage.

    Fungsi ini digunakan setelah data berhasil diperbarui
    atau dihapus dari database.
    """

    if not image_name:
        return True

    try:
        storage.delete(image_name)
        return True

    except Exception:
        logger.exception(
            "Gagal menghapus file gambar galeri: %s",
            image_name
        )

        return False


def _filter_galleries(request, queryset):
    """
    Helper bersama untuk pencarian, filter program, aktivitas,
    tahun, dan pengurutan dokumentasi galeri.
    """

    program_options = list(
        Program.objects.order_by("-year", "name")
    )
    valid_program_map = {prog.slug: prog for prog in program_options}

    search_query = request.GET.get("q", "").strip()
    selected_program = request.GET.get("program", "").strip()
    selected_activity = request.GET.get("activity", "").strip()
    selected_year = request.GET.get("year", "").strip()
    selected_sort = request.GET.get("sort", "newest").strip()

    active_program_obj = None
    if selected_program in valid_program_map:
        active_program_obj = valid_program_map[selected_program]
        queryset = queryset.filter(activity__program__slug=selected_program)
    elif selected_program == "tanpa-program":
        queryset = queryset.filter(activity__isnull=True)
    else:
        selected_program = ""

    activity_qs = (
        Activity.objects
        .select_related("program")
        .order_by("-date", "title")
    )
    if active_program_obj is not None:
        activity_qs = activity_qs.filter(program=active_program_obj)
    elif selected_program == "tanpa-program":
        activity_qs = Activity.objects.none()

    activity_options = list(activity_qs)
    valid_activity_map = {str(act.pk): act for act in activity_options}

    active_activity_obj = None
    if selected_activity in valid_activity_map:
        active_activity_obj = valid_activity_map[selected_activity]
        queryset = queryset.filter(activity_id=active_activity_obj.pk)
    else:
        selected_activity = ""

    if search_query:
        queryset = queryset.filter(
            Q(title__icontains=search_query)
            | Q(caption__icontains=search_query)
            | Q(activity__title__icontains=search_query)
            | Q(activity__location__icontains=search_query)
            | Q(activity__program__name__icontains=search_query)
        )

    if selected_year.isdigit():
        year_int = int(selected_year)
        if 1900 <= year_int <= 2100:
            queryset = queryset.filter(year=year_int)
        else:
            selected_year = ""
    else:
        selected_year = ""

    sort_options = {
        "newest": ("-year", "-created_at"),
        "oldest": ("year", "created_at"),
        "title": ("title", "-year", "-created_at"),
    }
    if selected_sort not in sort_options:
        selected_sort = "newest"

    queryset = queryset.order_by(*sort_options[selected_sort])

    query_params = request.GET.copy()
    query_params.pop("page", None)

    query_params_no_view = query_params.copy()
    query_params_no_view.pop("view", None)

    has_active_filters = bool(
        search_query
        or selected_program
        or selected_activity
        or selected_year
        or selected_sort != "newest"
    )

    return queryset, {
        "program_options": program_options,
        "activity_options": activity_options,
        "active_program_obj": active_program_obj,
        "active_activity_obj": active_activity_obj,
        "search_query": search_query,
        "selected_program": selected_program,
        "selected_activity": selected_activity,
        "selected_year": selected_year,
        "selected_sort": selected_sort,
        "query_string": query_params.urlencode(),
        "query_string_no_view": query_params_no_view.urlencode(),
        "has_active_filters": has_active_filters,
    }


def _build_gallery_albums(galleries):
    """
    Mengelompokkan foto galeri berdasarkan program induknya.
    Foto yang belum dikaitkan dengan aktivitas masuk ke Dokumentasi Umum.
    """

    album_map = {}

    for item in galleries:
        program = (
            item.activity.program
            if item.activity_id and item.activity.program_id
            else None
        )

        if program is not None:
            key = ("program", program.pk)
            if key not in album_map:
                album_map[key] = {
                    "key": program.slug,
                    "title": program.name,
                    "subtitle": program.get_status_display(),
                    "description": program.description,
                    "program": program,
                    "is_unlinked": False,
                    "count": 0,
                    "years": set(),
                    "photos": [],
                    "latest_year": item.year,
                }
        else:
            key = ("unlinked", 0)
            if key not in album_map:
                album_map[key] = {
                    "key": "tanpa-program",
                    "title": "Dokumentasi Umum",
                    "subtitle": "Kegiatan Umum",
                    "description": (
                        "Kumpulan foto dokumentasi yang belum dikaitkan "
                        "dengan program tertentu."
                    ),
                    "program": None,
                    "is_unlinked": True,
                    "count": 0,
                    "years": set(),
                    "photos": [],
                    "latest_year": item.year,
                }

        album = album_map[key]
        album["count"] += 1
        album["years"].add(item.year)
        if item.year > album["latest_year"]:
            album["latest_year"] = item.year
        if len(album["photos"]) < 4:
            album["photos"].append(item)

    albums = []
    for album in album_map.values():
        min_year = min(album["years"])
        max_year = max(album["years"])
        album["year_label"] = (
            str(max_year) if min_year == max_year else f"{min_year}–{max_year}"
        )
        del album["years"]
        albums.append(album)

    albums.sort(
        key=lambda a: (a["is_unlinked"], -a["latest_year"], a["title"].lower())
    )
    return albums


# =========================================================
# GALERI PUBLIK
# =========================================================

def gallery_public(request):
    """
    Menampilkan dokumentasi galeri kepada seluruh pengunjung.
    Mendukung pencarian, filter program/aktivitas/tahun,
    pengurutan, mode tampilan grid & album, serta pagination.
    """

    base_qs = Gallery.objects.select_related(
        "activity",
        "activity__program",
        "uploaded_by",
    )

    filtered_galleries, filter_ctx = _filter_galleries(request, base_qs)

    selected_view = request.GET.get("view", "grid").strip().lower()
    if selected_view not in {"grid", "album"}:
        selected_view = "grid"

    albums = []
    if selected_view == "album":
        albums = _build_gallery_albums(filtered_galleries)
        paginator = Paginator(filtered_galleries, 12)
        page_obj = paginator.get_page(request.GET.get("page"))
    else:
        paginator = Paginator(filtered_galleries, 12)
        page_obj = paginator.get_page(request.GET.get("page"))

    years = list(
        Gallery.objects
        .order_by("-year")
        .values_list("year", flat=True)
        .distinct()
    )

    total_all_galleries = Gallery.objects.count()
    unlinked_count = Gallery.objects.filter(activity__isnull=True).count()
    total_program_albums = (
        Program.objects
        .filter(activities__gallery_items__isnull=False)
        .distinct()
        .count()
    )
    total_albums = total_program_albums + (1 if unlinked_count > 0 else 0)

    context = {
        "galleries": page_obj,
        "page_obj": page_obj,
        "filtered_count": paginator.count,
        "total_all_galleries": total_all_galleries,
        "total_albums": total_albums,
        "unlinked_count": unlinked_count,
        "years": years,
        "total_years": len(years),
        "selected_view": selected_view,
        "albums": albums,
        "is_admin": is_admin(request.user),
        **filter_ctx,
    }

    return render(
        request,
        "gallery/public_gallery.html",
        context
    )


# =========================================================
# PENGELOLAAN GALERI ADMIN
# =========================================================

@admin_required
def gallery_list(request):
    """
    Menampilkan seluruh dokumentasi untuk dikelola Admin.
    Mendukung pencarian, filter program/aktivitas/tahun,
    pengurutan, serta pagination sambil menjaga konteks lama.
    """

    base_qs = Gallery.objects.select_related(
        "activity",
        "activity__program",
        "uploaded_by",
    )

    filtered_galleries, filter_ctx = _filter_galleries(request, base_qs)

    paginator = Paginator(filtered_galleries, 12)
    page_obj = paginator.get_page(request.GET.get("page"))

    years = list(
        Gallery.objects
        .order_by("-year")
        .values_list("year", flat=True)
        .distinct()
    )

    context = {
        "galleries": page_obj,
        "page_obj": page_obj,
        "years": years,
        "total_galleries": paginator.count,
        "total_all_galleries": Gallery.objects.count(),
        **filter_ctx,
    }

    return render(
        request,
        "gallery/gallery_list.html",
        context
    )


# =========================================================
# TAMBAH DOKUMENTASI
# =========================================================

@admin_required
def gallery_create(request):
    """
    Menambahkan dokumentasi galeri baru.
    """

    if request.method == "POST":

        form = GalleryForm(
            request.POST,
            request.FILES
        )

        if form.is_valid():

            gallery = form.save(commit=False)

            # Mencatat Admin yang mengunggah dokumentasi.
            gallery.uploaded_by = request.user

            gallery.save()

            messages.success(
                request,
                "Dokumentasi berhasil ditambahkan ke galeri."
            )

            return redirect("gallery:list")

        messages.error(
            request,
            "Dokumentasi gagal ditambahkan. Silakan periksa kembali formulir."
        )

    else:
        form = GalleryForm()

    context = {
        "form": form,
        "page_title": "Tambah Dokumentasi",
        "button_text": "Simpan Dokumentasi",
    }

    return render(
        request,
        "gallery/gallery_form.html",
        context
    )


# =========================================================
# EDIT DOKUMENTASI
# =========================================================

@admin_required
def gallery_update(request, pk):
    """
    Memperbarui dokumentasi berdasarkan ID.

    Jika foto diganti, file foto sebelumnya akan dihapus
    setelah perubahan berhasil disimpan.
    """

    gallery = get_object_or_404(
        Gallery,
        pk=pk
    )

    if request.method == "POST":

        old_image_name = (
            gallery.image.name if gallery.image else None
        )

        old_image_storage = gallery.image.storage if gallery.image else None

        form = GalleryForm(
            request.POST,
            request.FILES,
            instance=gallery
        )

        if form.is_valid():

            updated_gallery = form.save()

            new_image_name = (
                updated_gallery.image.name
                if updated_gallery.image
                else None
            )

            # Hapus foto lama hanya jika Admin menggantinya.
            if (
                old_image_name
                and old_image_name != new_image_name
                and old_image_storage
            ):

                deleted = delete_gallery_image(
                    old_image_name,
                    old_image_storage
                )

                if not deleted:
                    messages.warning(
                        request,
                        "Dokumentasi berhasil diperbarui, tetapi file foto lama gagal dihapus dari penyimpanan."
                    )

            messages.success(
                request,
                "Dokumentasi berhasil diperbarui."
            )

            return redirect("gallery:list")

        messages.error(
            request,
            "Dokumentasi gagal diperbarui. Silakan periksa kembali formulir."
        )

    else:

        form = GalleryForm(
            instance=gallery
        )

    context = {
        "form": form,
        "gallery": gallery,
        "page_title": "Edit Dokumentasi",
        "button_text": "Simpan Perubahan",
    }

    return render(
        request,
        "gallery/gallery_form.html",
        context
    )


# =========================================================
# HAPUS DOKUMENTASI
# =========================================================

@admin_required
def gallery_delete(request, pk):
    """
    Menampilkan konfirmasi penghapusan melalui GET.

    Penghapusan hanya dilakukan melalui POST.
    File gambar juga dihapus dari media storage.
    """

    gallery = get_object_or_404(
        Gallery,
        pk=pk
    )

    if request.method == "POST":

        title = gallery.title

        image_name = (
            gallery.image.name if gallery.image else None
        )

        image_storage = (
            gallery.image.storage if gallery.image else None
        )

        # Hapus data dokumentasi dari database.
        gallery.delete()

        # Hapus file gambar setelah data berhasil dihapus.
        if image_name and image_storage:

            deleted = delete_gallery_image(
                image_name,
                image_storage
            )

            if not deleted:

                messages.warning(
                    request,
                    f'Dokumentasi "{title}" berhasil dihapus, tetapi file fotonya gagal dihapus dari penyimpanan.'
                )

                return redirect("gallery:list")

        messages.success(
            request,
            f'Dokumentasi "{title}" berhasil dihapus.'
        )

        return redirect("gallery:list")

    return render(
        request,
        "gallery/gallery_confirm_delete.html",
        {
            "gallery": gallery,
        }
    )