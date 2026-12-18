
from django.urls import path
from . import views

app_name = "donations"

urlpatterns = [
    # Daftar seluruh data donasi
    path(
        "",
        views.donation_list,
        name="list"
    ),

    # Tambah data donasi
    path(
        "tambah/",
        views.donation_create,
        name="create"
    ),

    # Edit data donasi
    path(
        "<int:pk>/edit/",
        views.donation_update,
        name="update"
    ),

    # Hapus data donasi
    path(
        "<int:pk>/hapus/",
        views.donation_delete,
        name="delete"
    ),
]
