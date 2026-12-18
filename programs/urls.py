
from django.urls import path

from . import views


app_name = "programs"


urlpatterns = [
    # Daftar dan pengelolaan program
    path(
        "",
        views.program_list,
        name="list"
    ),

    # Menambahkan program baru
    path(
        "tambah/",
        views.program_create,
        name="create"
    ),

    # Mengedit program berdasarkan slug
    path(
        "<slug:slug>/edit/",
        views.program_update,
        name="update"
    ),

    # Menghapus program berdasarkan slug
    path(
        "<slug:slug>/hapus/",
        views.program_delete,
        name="delete"
    ),
]
