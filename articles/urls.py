from django.urls import path

from . import views


app_name = "articles"

urlpatterns = [
    # Daftar artikel untuk pengelolaan
    path(
        "",
        views.article_list,
        name="list",
    ),

    # Tambah artikel
    path(
        "tambah/",
        views.article_create,
        name="create",
    ),

    # Edit artikel
    path(
        "<slug:slug>/edit/",
        views.article_update,
        name="update",
    ),

    # Hapus artikel
    path(
        "<slug:slug>/hapus/",
        views.article_delete,
        name="delete",
    ),

    # Detail artikel
    path(
        "<slug:slug>/",
        views.article_detail,
        name="detail",
    ),
]