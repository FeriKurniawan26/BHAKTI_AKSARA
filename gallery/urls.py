
from django.urls import path
from . import views

app_name = "gallery"

urlpatterns = [

    # =====================================================
    # GALERI PUBLIK
    # Dapat diakses oleh seluruh pengunjung tanpa login
    # URL: /galeri/
    # =====================================================

    path(
        "",
        views.gallery_public,
        name="public"
    ),

    # =====================================================
    # PENGELOLAAN GALERI ADMIN
    # Hanya dapat diakses oleh Admin
    # URL: /galeri/kelola/
    # =====================================================

    path(
        "kelola/",
        views.gallery_list,
        name="list"
    ),

    # =====================================================
    # TAMBAH DOKUMENTASI
    # URL: /galeri/tambah/
    # =====================================================

    path(
        "tambah/",
        views.gallery_create,
        name="create"
    ),

    # =====================================================
    # EDIT DOKUMENTASI
    # URL: /galeri/<id>/edit/
    # =====================================================

    path(
        "<int:pk>/edit/",
        views.gallery_update,
        name="update"
    ),

    # =====================================================
    # HAPUS DOKUMENTASI
    # URL: /galeri/<id>/hapus/
    # =====================================================

    path(
        "<int:pk>/hapus/",
        views.gallery_delete,
        name="delete"
    ),

]
