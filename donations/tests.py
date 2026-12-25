
from datetime import date

from django.test import TestCase
from django.urls import reverse
from django.contrib.auth.models import User, Permission

from programs.models import Program
from .models import Donation


class DonationTestCase(TestCase):
    """Data dasar untuk seluruh pengujian aplikasi Donations."""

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

    def create_donation(self, **overrides):
        """Membuat data donasi untuk kebutuhan pengujian."""

        data = {
            "donor_name": "Budi Santoso",
            "amount": 500000,
            "donation_date": date(2026, 12, 17),
            "method": "transfer",
            "program": self.program,
            "status": "received",
            "notes": "Donasi untuk kegiatan sosial.",
            "recorded_by": self.admin,
        }

        data.update(overrides)

        return Donation.objects.create(**data)

    def grant_permissions(self, user, *codenames):
        """Memberikan permission tertentu kepada pengguna."""

        for codename in codenames:
            permission = Permission.objects.get(
                content_type__app_label="donations",
                codename=codename
            )
            user.user_permissions.add(permission)


# =========================================================
# 1. PENGUJIAN AKSES DAN AUTENTIKASI
# =========================================================

class DonationAccessTest(DonationTestCase):

    def test_pengunjung_tanpa_login_diarahkan_ke_login(self):
        response = self.client.get(reverse("donations:list"))

        self.assertEqual(response.status_code, 302)
        self.assertIn("/accounts/login/", response.url)

    def test_pengguna_biasa_tidak_bisa_melihat_donasi(self):
        self.client.force_login(self.normal_user)

        response = self.client.get(reverse("donations:list"))

        self.assertEqual(response.status_code, 403)

    def test_pengguna_tanpa_izin_tidak_bisa_menambahkan_donasi(self):
        self.client.force_login(self.normal_user)

        response = self.client.get(reverse("donations:create"))

        self.assertEqual(response.status_code, 403)

    def test_admin_dapat_melihat_data_donasi(self):
        self.create_donation()
        self.client.force_login(self.admin)

        response = self.client.get(reverse("donations:list"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Budi Santoso")


# =========================================================
# 2. PENGUJIAN CRUD DONASI
# =========================================================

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
        self.assertEqual(donation.status, "received")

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
        self.assertEqual(donation.donor_name, "Budi Santoso Updated")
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


# =========================================================
# 3. PENGUJIAN FILTER DAN PENCARIAN
# =========================================================

class DonationFilterTest(DonationTestCase):

    def setUp(self):
        super().setUp()
        self.client.force_login(self.admin)
        self.url = reverse("donations:list")

    def test_filter_status_terverifikasi(self):
        self.create_donation(
            donor_name="Donatur Terverifikasi",
            status="verified"
        )

        self.create_donation(
            donor_name="Donatur Menunggu",
            status="received"
        )

        response = self.client.get(
            self.url,
            {"status": "verified"}
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.context["page_obj"].paginator.count,
            1
        )
        self.assertEqual(response.context["verified_donations"], 1)

    def test_filter_metode_tunai(self):
        self.create_donation(
            donor_name="Donatur Transfer",
            method="transfer"
        )

        self.create_donation(
            donor_name="Donatur Tunai",
            method="cash"
        )

        response = self.client.get(
            self.url,
            {"method": "cash"}
        )

        self.assertEqual(
            response.context["page_obj"].paginator.count,
            1
        )

        self.assertEqual(
            response.context["donations"][0].method,
            "cash"
        )

    def test_filter_program_tujuan(self):
        program_lain = Program.objects.create(
            name="Program Pendidikan",
            description="Program pendidikan.",
            year=2026,
            status="planned"
        )

        self.create_donation(
            donor_name="Donatur Santunan"
        )

        self.create_donation(
            donor_name="Donatur Pendidikan",
            program=program_lain
        )

        response = self.client.get(
            self.url,
            {"program": program_lain.pk}
        )

        self.assertEqual(
            response.context["page_obj"].paginator.count,
            1
        )

        self.assertEqual(
            response.context["donations"][0].program,
            program_lain
        )

    def test_pencarian_nama_donatur(self):
        self.create_donation(donor_name="Budi Santoso")
        self.create_donation(donor_name="Siti Aminah")

        response = self.client.get(
            self.url,
            {"search": "Siti"}
        )

        self.assertEqual(
            response.context["page_obj"].paginator.count,
            1
        )

        self.assertEqual(
            response.context["donations"][0].donor_name,
            "Siti Aminah"
        )

    def test_pencarian_nama_program(self):
        program_lain = Program.objects.create(
            name="Bantuan Pendidikan",
            description="Program bantuan pendidikan.",
            year=2026,
            status="planned"
        )

        self.create_donation(program=program_lain)

        response = self.client.get(
            self.url,
            {"search": "Bantuan Pendidikan"}
        )

        self.assertEqual(
            response.context["page_obj"].paginator.count,
            1
        )

    def test_filter_rentang_tanggal(self):
        self.create_donation(
            donation_date=date(2026, 12, 17)
        )

        self.create_donation(
            donor_name="Donatur Tanggal 18",
            donation_date=date(2026, 12, 18)
        )

        self.create_donation(
            donor_name="Donatur Tanggal 19",
            donation_date=date(2026, 12, 19)
        )

        response = self.client.get(
            self.url,
            {
                "date_from": "2026-12-18",
                "date_to": "2026-12-18",
            }
        )

        self.assertEqual(
            response.context["page_obj"].paginator.count,
            1
        )

        self.assertEqual(
            response.context["donations"][0].donor_name,
            "Donatur Tanggal 18"
        )

    def test_rentang_tanggal_tidak_valid(self):
        self.create_donation(donor_name="Donatur Pertama")
        self.create_donation(donor_name="Donatur Kedua")

        response = self.client.get(
            self.url,
            {
                "date_from": "2026-12-20",
                "date_to": "2026-12-10",
            }
        )

        self.assertEqual(response.status_code, 200)

        self.assertTrue(
            response.context["filter_form"].errors
        )

        # Filter tidak valid tidak boleh menyembunyikan data.
        self.assertEqual(
            response.context["page_obj"].paginator.count,
            2
        )


# =========================================================
# 4. PENGUJIAN PAGINATION DAN RINGKASAN
# =========================================================

class DonationPaginationTest(DonationTestCase):

    def setUp(self):
        super().setUp()
        self.client.force_login(self.admin)

    def test_pagination_sepuluh_data_per_halaman(self):

        for number in range(11):
            self.create_donation(
                donor_name=f"Donatur {number}"
            )

        response = self.client.get(
            reverse("donations:list")
        )

        page_obj = response.context["page_obj"]

        self.assertEqual(
            page_obj.paginator.num_pages,
            2
        )

        self.assertEqual(
            len(response.context["donations"]),
            10
        )

        response_page_two = self.client.get(
            reverse("donations:list"),
            {"page": 2}
        )

        self.assertEqual(
            len(response_page_two.context["donations"]),
            1
        )

    def test_ringkasan_mengikuti_filter_status(self):

        self.create_donation(
            donor_name="Donatur Terverifikasi",
            amount=300000,
            status="verified"
        )

        self.create_donation(
            donor_name="Donatur Diterima",
            amount=200000,
            status="received"
        )

        response = self.client.get(
            reverse("donations:list"),
            {"status": "verified"}
        )

        self.assertEqual(
            response.context["total_donations"],
            1
        )

        self.assertEqual(
            response.context["total_amount"],
            300000
        )

        self.assertEqual(
            response.context["verified_donations"],
            1
        )

        self.assertEqual(
            response.context["received_donations"],
            0
        )


# =========================================================
# 5. PENGUJIAN KEAMANAN VERIFIKASI
# =========================================================

class DonationVerificationTest(DonationTestCase):

    def test_pengguna_tanpa_izin_verifikasi_tidak_bisa_mengubah_status(self):

        donation = self.create_donation()

        self.grant_permissions(
            self.normal_user,
            "change_donation"
        )

        self.client.force_login(self.normal_user)

        response = self.client.post(
            reverse("donations:update", args=[donation.pk]),
            {
                "donor_name": "Budi Santoso",
                "amount": 500000,
                "donation_date": "2026-12-17",
                "method": "transfer",
                "program": self.program.pk,
                "status": "verified",
                "notes": "Percobaan perubahan status.",
            }
        )

        donation.refresh_from_db()

        self.assertEqual(response.status_code, 302)
        self.assertEqual(donation.status, "received")

    def test_pengguna_dengan_izin_verifikasi_dapat_mengubah_status(self):

        donation = self.create_donation()

        self.grant_permissions(
            self.normal_user,
            "change_donation",
            "verify_donation"
        )

        self.client.force_login(self.normal_user)

        response = self.client.post(
            reverse("donations:update", args=[donation.pk]),
            {
                "donor_name": "Budi Santoso",
                "amount": 500000,
                "donation_date": "2026-12-17",
                "method": "transfer",
                "program": self.program.pk,
                "status": "verified",
                "notes": "Transaksi berhasil diverifikasi.",
            }
        )

        donation.refresh_from_db()

        self.assertEqual(response.status_code, 302)
        self.assertEqual(donation.status, "verified")

    def test_pengguna_add_tidak_bisa_mengirim_status_verified(self):

        self.grant_permissions(
            self.normal_user,
            "add_donation"
        )

        self.client.force_login(self.normal_user)

        response = self.client.post(
            reverse("donations:create"),
            {
                "donor_name": "Donatur Baru",
                "amount": 100000,
                "donation_date": "2026-12-17",
                "method": "cash",
                "program": self.program.pk,
                "status": "verified",
                "notes": "Pengujian keamanan.",
            }
        )

        self.assertEqual(response.status_code, 302)

        donation = Donation.objects.get(
            donor_name="Donatur Baru"
        )

        self.assertEqual(donation.status, "received")
        self.assertEqual(donation.recorded_by, self.normal_user)
