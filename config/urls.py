
from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static

urlpatterns = [
    path("admin/", admin.site.urls),

    # Halaman utama
    path("", include("core.urls")),

    # Akun pengguna
    path("accounts/", include("accounts.urls")),

    # Artikel
    path("artikel/", include("articles.urls")),

    # Program kegiatan
    path("program/", include("programs.urls")),

    # Galeri
    path("galeri/", include("gallery.urls")),

    # Pengelolaan donasi
    path("donasi/", include("donations.urls")),

    # Kontak dan pesan masuk
    path("kontak/", include("contacts.urls")),
]

if settings.DEBUG:
    urlpatterns += static(
        settings.MEDIA_URL,
        document_root=settings.MEDIA_ROOT
    )
