
from django.db import models
from django.conf import settings
from django.core.validators import (
    MinValueValidator,
    MaxValueValidator,
)
from django.core.exceptions import ValidationError


# =========================================================
# VALIDASI FILE GAMBAR
# =========================================================

MAX_IMAGE_SIZE = 10 * 1024 * 1024  # 10 MB


def validate_image_size(image):
    """
    Membatasi ukuran gambar maksimal 10 MB.
    Validasi dilakukan di sisi server.
    """

    if image and image.size > MAX_IMAGE_SIZE:
        raise ValidationError(
            "Ukuran gambar maksimal adalah 10 MB."
        )


# =========================================================
# MODEL GALERI
# =========================================================

class Gallery(models.Model):

    title = models.CharField(
        max_length=200,
        verbose_name="Judul Dokumentasi"
    )

    image = models.ImageField(
        upload_to="gallery/",
        validators=[validate_image_size],
        verbose_name="Foto Dokumentasi"
    )

    caption = models.TextField(
        blank=True,
        verbose_name="Keterangan"
    )

    year = models.PositiveIntegerField(
        validators=[
            MinValueValidator(
                2000,
                message="Tahun dokumentasi minimal 2000."
            ),
            MaxValueValidator(
                2100,
                message="Tahun dokumentasi maksimal 2100."
            ),
        ],
        verbose_name="Tahun Kegiatan"
    )

    activity = models.ForeignKey(
        "programs.Activity",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="gallery_items",
        verbose_name="Aktivitas"
    )

    uploaded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="uploaded_gallery",
        verbose_name="Diunggah Oleh"
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name="Tanggal Dibuat"
    )

    # =====================================================
    # REPRESENTASI OBJEK
    # =====================================================

    def __str__(self):
        return self.title

    # =====================================================
    # METADATA MODEL
    # =====================================================

    class Meta:

        ordering = ["-year", "-created_at"]

        verbose_name = "Dokumentasi Galeri"

        verbose_name_plural = "Dokumentasi Galeri"

        indexes = [
            models.Index(
                fields=["year"],
                name="gallery_year_idx"
            ),
            models.Index(
                fields=["-created_at"],
                name="gallery_created_idx"
            ),
        ]
