
from django.contrib import admin
from .models import Donation


@admin.register(Donation)
class DonationAdmin(admin.ModelAdmin):
    list_display = (
        "donor_name",
        "amount",
        "donation_date",
        "method",
        "program",
        "status"
    )
    list_filter = ("method", "status", "donation_date")
    search_fields = ("donor_name",)
