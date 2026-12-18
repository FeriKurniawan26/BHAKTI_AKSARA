
from django.test import TestCase
from django.urls import reverse
from django.contrib.auth.models import User

from .models import ContactMessage


class ContactTestCase(TestCase):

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

    def create_message(self):
        return ContactMessage.objects.create(
            name="Budi Santoso",
            email="budi@example.com",
            subject="Informasi Kegiatan",
            message="Saya ingin mengetahui informasi kegiatan BHAKTI AKSARA."
        )


class ContactPublicTest(ContactTestCase):

    def test_pengunjung_dapat_membuka_form_kontak(self):
        response = self.client.get(
            reverse("contacts:create")
        )

        self.assertEqual(response.status_code, 200)

    def test_pengunjung_dapat_mengirim_pesan(self):
        response = self.client.post(
            reverse("contacts:create"),
            {
                "name": "Andi Pratama",
                "email": "andi@example.com",
                "subject": "Informasi Kegiatan",
                "message": "Saya ingin mengetahui informasi kegiatan sosial."
            }
        )

        self.assertEqual(ContactMessage.objects.count(), 1)

        contact = ContactMessage.objects.first()

        self.assertEqual(contact.name, "Andi Pratama")
        self.assertEqual(contact.email, "andi@example.com")
        self.assertFalse(contact.is_read)

        self.assertRedirects(
            response,
            reverse("contacts:create")
        )

    def test_pesan_tidak_valid_tidak_disimpan(self):
        response = self.client.post(
            reverse("contacts:create"),
            {
                "name": "A",
                "email": "email-tidak-valid",
                "subject": "AB",
                "message": "Pendek"
            }
        )

        self.assertEqual(ContactMessage.objects.count(), 0)
        self.assertEqual(response.status_code, 200)


class ContactAccessTest(ContactTestCase):

    def test_pengunjung_tanpa_login_diarahkan_ke_login(self):
        response = self.client.get(
            reverse("contacts:list")
        )

        self.assertEqual(response.status_code, 302)
        self.assertIn("/accounts/login/", response.url)

    def test_pengguna_biasa_tidak_bisa_mengelola_pesan(self):
        self.client.force_login(self.normal_user)

        response = self.client.get(
            reverse("contacts:list")
        )

        self.assertEqual(response.status_code, 403)

    def test_admin_dapat_melihat_daftar_pesan(self):
        self.create_message()
        self.client.force_login(self.admin)

        response = self.client.get(
            reverse("contacts:list")
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Budi Santoso")


class ContactManagementTest(ContactTestCase):

    def test_admin_dapat_membaca_detail_pesan(self):
        contact = self.create_message()
        self.client.force_login(self.admin)

        response = self.client.get(
            reverse("contacts:detail", args=[contact.pk])
        )

        contact.refresh_from_db()

        self.assertEqual(response.status_code, 200)
        self.assertTrue(contact.is_read)

    def test_admin_dapat_mengubah_status_pesan(self):
        contact = self.create_message()
        self.client.force_login(self.admin)

        response = self.client.post(
            reverse("contacts:toggle_read", args=[contact.pk])
        )

        contact.refresh_from_db()

        self.assertEqual(response.status_code, 302)
        self.assertTrue(contact.is_read)

    def test_admin_dapat_menghapus_pesan(self):
        contact = self.create_message()
        self.client.force_login(self.admin)

        response = self.client.post(
            reverse("contacts:delete", args=[contact.pk])
        )

        self.assertEqual(response.status_code, 302)
        self.assertFalse(
            ContactMessage.objects.filter(pk=contact.pk).exists()
        )
