
from django.contrib import admin
from .models import Gallery


@admin.register(Gallery)
class GalleryAdmin(admin.ModelAdmin):
    list_display = ("title", "year", "activity", "uploaded_by")
    list_filter = ("year",)
    search_fields = ("title", "caption")
