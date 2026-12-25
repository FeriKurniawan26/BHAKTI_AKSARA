from django.db import models
from django.conf import settings


class Donation(models.Model):

    METHOD_CHOICES = [
        ("transfer", "Transfer Bank"),
        ("cash", "Tunai"),
        ("ewallet", "E-Wallet"),
        ("other", "Lainnya"),
    ]

    STATUS_CHOICES = [
        ("received", "Diterima"),
        ("verified", "Terverifikasi"),
    ]

    donor_name = models.CharField(max_length=150)
    amount = models.PositiveBigIntegerField()
    donation_date = models.DateField()

    method = models.CharField(
        max_length=20,
        choices=METHOD_CHOICES
    )

    program = models.ForeignKey(
        "programs.Program",
        on_delete=models.PROTECT,
        related_name="donations"
    )

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default="received"
    )

    notes = models.TextField(blank=True)

    recorded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="recorded_donations"
    )

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.donor_name} - Rp{self.amount:,}"

    class Meta:
        ordering = ["-donation_date", "-created_at"]

        permissions = [
            (
                "verify_donation",
                "Can verify donation"
            ),
        ]