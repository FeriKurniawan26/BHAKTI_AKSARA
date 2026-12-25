
from django.contrib import admin

from .models import Donation


@admin.register(Donation)
class DonationAdmin(admin.ModelAdmin):

    list_display = (
        "donor_name",
        "formatted_amount",
        "donation_date",
        "method",
        "program",
        "status",
        "recorded_by",
        "created_at",
    )

    list_filter = (
        "method",
        "status",
        "program",
        "donation_date",
    )

    search_fields = (
        "donor_name",
        "program__name",
        "recorded_by__username",
        "notes",
    )

    date_hierarchy = "donation_date"

    ordering = (
        "-donation_date",
        "-created_at",
    )

    list_select_related = (
        "program",
        "recorded_by",
    )

    list_per_page = 25

    list_display_links = ("donor_name",)

    empty_value_display = "—"

    readonly_fields = (
        "recorded_by",
        "created_at",
    )

    fieldsets = (
        (
            "Informasi Donatur",
            {
                "fields": (
                    "donor_name",
                    "amount",
                    "donation_date",
                    "method",
                    "program",
                )
            }
        ),
        (
            "Status dan Catatan",
            {
                "fields": (
                    "status",
                    "notes",
                )
            }
        ),
        (
            "Informasi Pencatatan",
            {
                "fields": (
                    "recorded_by",
                    "created_at",
                )
            }
        ),
    )

    @admin.display(
        description="Nominal Donasi",
        ordering="amount"
    )
    def formatted_amount(self, obj):

        return "Rp {:,}".format(
            obj.amount
        ).replace(",", ".")

    def get_readonly_fields(self, request, obj=None):

        readonly = list(
            super().get_readonly_fields(request, obj)
        )

        # Hanya pengguna yang memiliki permission
        # verifikasi atau superuser yang boleh mengubah status.
        can_verify = (
            request.user.is_superuser
            or request.user.has_perm(
                "donations.verify_donation"
            )
        )

        if not can_verify:
            readonly.append("status")

        return tuple(readonly)

    def save_model(self, request, obj, form, change):

        # Petugas pencatat diisi otomatis dari akun login.
        if not obj.recorded_by_id:
            obj.recorded_by = request.user

        super().save_model(
            request,
            obj,
            form,
            change
        )
