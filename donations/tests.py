
from datetime import date

from django.test import TestCase
from django.urls import reverse
from django.contrib.auth.models import User, Permission
from django.contrib.contenttypes.models import ContentType

from programs.models import Program
from .models import Donation


class DonationTestCase(TestCase):

    def setUp(self):
        self.admin = User.objects.create_superuser(
            username="admin_test",
            email="admin@test.com",
            password="AdminTest123!"
        )

        self.normal_user = User.objects.create_user(
            username="user_test",
            email="user@test.com",
            password="UserTest123!"
        )

        self.program = Program.objects.create(
            name="Santunan Anak Yatim",
            description="Program santunan anak yatim dan dhuafa.",
            year=2026,
            status="planned"
        )

    def create_donation(self):
        return Donation.objects.create(
            donor_name="Budi Santoso",
            amount=500000,
            donation_date=date(2026, 12, 17),
            method="transfer",
            program=self.program,
            status="received",
            notes="Donasi untuk kegiatan sosial.",
            recorded_by=self.admin
        )


class DonationAccessTest(DonationTestCase):

    def test_pengunjung_tanpa_login_diarahkan_ke_login(self):
        response = self.client.get(
            reverse("donations:list")
        )

        self.assertEqual(response.status_code, 302)
        self.assertIn("/accounts/login/", response.url)

    def test_pengguna_biasa_tidak_bisa_melihat_donasi(self):
        self.client.force_login(self.normal_user)

        response = self.client.get(
            reverse("donations:list")
        )

        self.assertEqual(response.status_code, 403)

    def test_pengguna_tanpa_izin_tidak_bisa_menambahkan_donasi(self):
        self.client.force_login(self.normal_user)

        response = self.client.get(
            reverse("donations:create")
        )

        self.assertEqual(response.status_code, 403)

    def test_admin_dapat_melihat_data_donasi(self):
        self.create_donation()
        self.client.force_login(self.admin)

        response = self.client.get(
            reverse("donations:list")
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Budi Santoso")


class DonationCRUDTest(DonationTestCase):

    def test_admin_dapat_menambahkan_donasi(self):
        self.client.force_login(self.admin)

        response = self.client.post(
            reverse("donations:create"),
            {
                "donor_name": "Andi Pratama",
                "amount": 750000,
                "donation_date": "2026-12-17",
                "method": "transfer",
                "program": self.program.pk,
                "status": "received",
                "notes": "Bantuan kegiatan santunan.",
            }
        )

        self.assertEqual(Donation.objects.count(), 1)

        donation = Donation.objects.first()

        self.assertEqual(donation.donor_name, "Andi Pratama")
        self.assertEqual(donation.recorded_by, self.admin)

        self.assertRedirects(
            response,
            reverse("donations:list")
        )

    def test_admin_dapat_mengedit_donasi(self):
        donation = self.create_donation()
        self.client.force_login(self.admin)

        response = self.client.post(
            reverse("donations:update", args=[donation.pk]),
            {
                "donor_name": "Budi Santoso Updated",
                "amount": 1000000,
                "donation_date": "2026-12-17",
                "method": "cash",
                "program": self.program.pk,
                "status": "verified",
                "notes": "Donasi telah diverifikasi.",
            }
        )

        donation.refresh_from_db()

        self.assertEqual(response.status_code, 302)
        self.assertEqual(
            donation.donor_name,
            "Budi Santoso Updated"
        )
        self.assertEqual(donation.amount, 1000000)
        self.assertEqual(donation.status, "verified")

    def test_get_hapus_donasi_hanya_menampilkan_konfirmasi(self):
        donation = self.create_donation()
        self.client.force_login(self.admin)

        response = self.client.get(
            reverse("donations:delete", args=[donation.pk])
        )

        self.assertEqual(response.status_code, 200)
        self.assertTrue(
            Donation.objects.filter(pk=donation.pk).exists()
        )

    def test_admin_dapat_menghapus_donasi(self):
        donation = self.create_donation()
        self.client.force_login(self.admin)

        response = self.client.post(
            reverse("donations:delete", args=[donation.pk])
        )

        self.assertEqual(response.status_code, 302)
        self.assertFalse(
            Donation.objects.filter(pk=donation.pk).exists()
        )
