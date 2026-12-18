
from django.urls import path
from . import views


app_name = "contacts"


urlpatterns = [
    # ==================================================
    # FORMULIR KONTAK PUBLIK
    # Dapat diakses pengunjung tanpa login.
    # URL: /kontak/
    # ==================================================
    path(
        "",
        views.contact_create,
        name="create"
    ),

    # ==================================================
    # DAFTAR PESAN MASUK
    # Khusus Admin.
    # URL: /kontak/pesan/
    # ==================================================
    path(
        "pesan/",
        views.contact_list,
        name="list"
    ),

    # ==================================================
    # DETAIL PESAN
    # Khusus Admin.
    # URL: /kontak/pesan/1/
    # ==================================================
    path(
        "pesan/<int:pk>/",
        views.contact_detail,
        name="detail"
    ),

    # ==================================================
    # UBAH STATUS PESAN
    # Mengubah status sudah dibaca/belum dibaca.
    # Hanya menerima metode POST.
    # ==================================================
    path(
        "pesan/<int:pk>/status/",
        views.contact_toggle_read,
        name="toggle_read"
    ),

    # ==================================================
    # HAPUS PESAN
    # GET  : Halaman konfirmasi penghapusan.
    # POST : Proses penghapusan pesan.
    # ==================================================
    path(
        "pesan/<int:pk>/hapus/",
        views.contact_delete,
        name="delete"
    ),
]
