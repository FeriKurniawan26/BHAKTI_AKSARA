from django.urls import path

from . import views


app_name = "programs"


urlpatterns = [
    # Katalog program publik (tanpa login)
    path(
        "katalog/",
        views.program_public_list,
        name="public"
    ),

    # <--- TAMBAHAN BARU: Manajemen Aktivitas khusus Admin (wajib di atas <slug:slug>/)
    path(
        "aktivitas/",
        views.activity_list,
        name="activity_list"
    ),
    path(
        "aktivitas/tambah/",
        views.activity_create,
        name="activity_create"
    ),
    path(
        "aktivitas/<int:pk>/edit/",
        views.activity_update,
        name="activity_update"
    ),
    path(
        "aktivitas/<int:pk>/hapus/",
        views.activity_delete,
        name="activity_delete"
    ),
    # <--- AKHIR TAMBAHAN BARU

    # Daftar dan pengelolaan program (Admin)
    path(
        "",
        views.program_list,
        name="list"
    ),

    # Menambahkan program baru (Admin)
    path(
        "tambah/",
        views.program_create,
        name="create"
    ),

    # Mengedit program berdasarkan slug (Admin)
    path(
        "<slug:slug>/edit/",
        views.program_update,
        name="update"
    ),

    # Menghapus program berdasarkan slug (Admin)
    path(
        "<slug:slug>/hapus/",
        views.program_delete,
        name="delete"
    ),

    # Detail program publik berdasarkan slug (wajib paling bawah)
    path(
        "<slug:slug>/",
        views.program_detail,
        name="detail"
    ),
]