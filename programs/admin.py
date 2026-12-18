
from django.contrib import admin
from django.utils.html import format_html

from .models import Program, Activity


class ActivityInline(admin.TabularInline):
    """
    Menampilkan aktivitas di dalam halaman pengelolaan Program.
    """

    model = Activity
    extra = 0

    fields = (
        "title",
        "date",
        "location",
        "description",
    )

    ordering = ("-date",)


@admin.register(Program)
class ProgramAdmin(admin.ModelAdmin):
    """
    Konfigurasi Django Admin untuk Program.
    """

    list_display = (
        "name",
        "year",
        "status",
        "target",
        "image_preview",
        "created_at",
    )

    list_filter = (
        "year",
        "status",
        "created_at",
    )

    search_fields = (
        "name",
        "description",
        "target",
        "slug",
    )

    prepopulated_fields = {
        # Slug dibuat otomatis oleh model.
        # Tidak perlu mengisi field ini.
    }

    readonly_fields = (
        "slug",
        "created_at",
        "image_preview",
    )

    ordering = (
        "-year",
        "-created_at",
    )

    list_per_page = 20

    inlines = [
        ActivityInline,
    ]

    fieldsets = (
        (
            "Informasi Program",
            {
                "fields": (
                    "name",
                    "slug",
                    "description",
                    "target",
                )
            }
        ),
        (
            "Pelaksanaan Program",
            {
                "fields": (
                    "year",
                    "status",
                )
            }
        ),
        (
            "Dokumentasi",
            {
                "fields": (
                    "image",
                    "image_preview",
                )
            }
        ),
        (
            "Informasi Sistem",
            {
                "fields": (
                    "created_at",
                )
            }
        ),
    )

    @admin.display(description="Pratinjau Gambar")
    def image_preview(self, obj):
        if obj and obj.image:
            return format_html(
                '<img src="{}" width="100" height="70" '
                'style="object-fit:cover; border-radius:8px;" />',
                obj.image.url,
            )

        return "Belum ada gambar"


@admin.register(Activity)
class ActivityAdmin(admin.ModelAdmin):
    """
    Konfigurasi Django Admin untuk Activity.
    """

    list_display = (
        "title",
        "program",
        "date",
        "location",
        "created_at",
    )

    list_filter = (
        "date",
        "program",
    )

    search_fields = (
        "title",
        "description",
        "location",
        "program__name",
    )

    autocomplete_fields = (
        "program",
    )

    readonly_fields = (
        "created_at",
    )

    ordering = (
        "-date",
    )

    list_per_page = 20

    fieldsets = (
        (
            "Informasi Aktivitas",
            {
                "fields": (
                    "program",
                    "title",
                    "description",
                )
            }
        ),
        (
            "Pelaksanaan",
            {
                "fields": (
                    "date",
                    "location",
                )
            }
        ),
        (
            "Informasi Sistem",
            {
                "fields": (
                    "created_at",
                )
            }
        ),
    )
