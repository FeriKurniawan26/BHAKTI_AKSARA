
import logging
from functools import wraps

from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied

from .models import Gallery
from .forms import GalleryForm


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
# UTILITAS FILE GAMBAR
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


# =========================================================
# GALERI PUBLIK
# =========================================================

def gallery_public(request):
    """
    Menampilkan dokumentasi galeri kepada seluruh pengunjung.
    Tidak perlu login untuk melihat galeri.
    """

    galleries = (
        Gallery.objects
        .select_related("activity", "uploaded_by")
        .order_by("-year", "-created_at")
    )

    selected_year = request.GET.get("year", "").strip()

    if selected_year.isdigit():
        galleries = galleries.filter(
            year=int(selected_year)
        )

    years = (
        Gallery.objects
        .order_by("-year")
        .values_list("year", flat=True)
        .distinct()
    )

    context = {
        "galleries": galleries,
        "years": years,
        "selected_year": selected_year,
        "is_admin": is_admin(request.user),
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
    """

    galleries = (
        Gallery.objects
        .select_related("activity", "uploaded_by")
        .order_by("-year", "-created_at")
    )

    selected_year = request.GET.get("year", "").strip()

    if selected_year.isdigit():
        galleries = galleries.filter(
            year=int(selected_year)
        )

    years = (
        Gallery.objects
        .order_by("-year")
        .values_list("year", flat=True)
        .distinct()
    )

    context = {
        "galleries": galleries,
        "years": years,
        "selected_year": selected_year,
        "total_galleries": galleries.count(),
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
