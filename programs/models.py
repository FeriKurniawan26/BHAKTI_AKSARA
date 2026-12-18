
from django.db import models
from django.core.validators import MinValueValidator, MaxValueValidator
from django.utils.text import slugify


class Program(models.Model):

    STATUS_CHOICES = [
        ("planned", "Direncanakan"),
        ("ongoing", "Sedang Berlangsung"),
        ("completed", "Selesai"),
    ]

    name = models.CharField(
        max_length=200,
        verbose_name="Nama Program"
    )

    slug = models.SlugField(
        max_length=220,
        unique=True,
        blank=True,
        verbose_name="Slug"
    )

    description = models.TextField(
        verbose_name="Deskripsi Program"
    )

    target = models.CharField(
        max_length=200,
        blank=True,
        verbose_name="Target Program"
    )

    year = models.PositiveIntegerField(
        validators=[
            MinValueValidator(2000),
            MaxValueValidator(2100),
        ],
        verbose_name="Tahun Pelaksanaan"
    )

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default="planned",
        verbose_name="Status Program"
    )

    image = models.ImageField(
        upload_to="programs/",
        blank=True,
        null=True,
        verbose_name="Gambar Program"
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name="Tanggal Dibuat"
    )

    def save(self, *args, **kwargs):
        """
        Membuat slug secara otomatis dan memastikan
        slug tidak digunakan oleh program lain.
        """

        if not self.slug:

            base_slug = slugify(self.name) or "program"
            slug = base_slug
            counter = 1

            while Program.objects.filter(
                slug=slug
            ).exclude(pk=self.pk).exists():

                slug = f"{base_slug}-{counter}"
                counter += 1

            self.slug = slug

        super().save(*args, **kwargs)

    def __str__(self):
        return self.name

    class Meta:
        ordering = ["-year", "-created_at"]

        verbose_name = "Program"
        verbose_name_plural = "Daftar Program"

        indexes = [
            models.Index(
                fields=["-year", "-created_at"],
                name="program_year_created_idx"
            ),
            models.Index(
                fields=["status"],
                name="program_status_idx"
            ),
        ]


class Activity(models.Model):

    program = models.ForeignKey(
        Program,
        on_delete=models.CASCADE,
        related_name="activities",
        verbose_name="Program"
    )

    title = models.CharField(
        max_length=200,
        verbose_name="Nama Aktivitas"
    )

    description = models.TextField(
        verbose_name="Deskripsi Aktivitas"
    )

    date = models.DateField(
        verbose_name="Tanggal Pelaksanaan"
    )

    location = models.CharField(
        max_length=255,
        verbose_name="Lokasi Kegiatan"
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name="Tanggal Dibuat"
    )

    def __str__(self):
        return self.title

    class Meta:
        ordering = ["-date"]

        verbose_name = "Aktivitas"
        verbose_name_plural = "Daftar Aktivitas"

        indexes = [
            models.Index(
                fields=["-date"],
                name="activity_date_idx"
            ),
        ]
