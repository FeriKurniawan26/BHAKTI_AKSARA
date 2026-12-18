
from django.shortcuts import render

from articles.models import Article
from programs.models import Program
from gallery.models import Gallery


def home(request):
    """
    Halaman utama website BHAKTI AKSARA.

    Konten yang ditampilkan:
    - Artikel yang sudah diterbitkan.
    - Program kegiatan.
    - Dokumentasi galeri.

    Pengunjung hanya melihat konten publik.
    Artikel Draft tidak ditampilkan.
    """

    # ==============================
    # ARTIKEL PUBLIK
    # ==============================

    articles = (
        Article.objects
        .filter(status="published")
        .select_related("category", "author")
        .order_by("-created_at")[:3]
    )

    # ==============================
    # PROGRAM KEGIATAN
    # ==============================

    programs = (
        Program.objects
        .all()
        .order_by("-year", "-created_at")[:2]
    )

    # ==============================
    # GALERI KEGIATAN
    # ==============================

    galleries = (
        Gallery.objects
        .select_related("activity", "uploaded_by")
        .order_by("-created_at")[:4]
    )

    # ==============================
    # DATA HALAMAN UTAMA
    # ==============================

    context = {
        "articles": articles,
        "programs": programs,
        "galleries": galleries,
    }

    return render(
        request,
        "core/home.html",
        context
    )
