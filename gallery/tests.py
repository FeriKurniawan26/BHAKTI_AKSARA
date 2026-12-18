
from io import BytesIO

from django.test import TestCase
from django.urls import reverse
from django.contrib.auth.models import User
from django.core.files.uploadedfile import SimpleUploadedFile
from django.conf import settings
from PIL import Image
import os
import shutil
import tempfile

from .models import Gallery


class GalleryTestCase(TestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.temp_media = tempfile.mkdtemp()
        cls.settings_override = settings.MEDIA_ROOT
        settings.MEDIA_ROOT = cls.temp_media

    @classmethod
    def tearDownClass(cls):
        settings.MEDIA_ROOT = cls.settings_override
        shutil.rmtree(cls.temp_media, ignore_errors=True)
        super().tearDownClass()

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

    def create_test_image(self, name="test.jpg"):
        image = Image.new("RGB", (100, 100), color="blue")
        image_io = BytesIO()
        image.save(image_io, format="JPEG")
        image_io.seek(0)

        return SimpleUploadedFile(
            name,
            image_io.read(),
            content_type="image/jpeg"
        )

    def create_gallery(self):
        return Gallery.objects.create(
            title="Dokumentasi Kegiatan",
            image=self.create_test_image(),
            caption="Dokumentasi kegiatan sosial BHAKTI AKSARA.",
            year=2026,
            uploaded_by=self.admin
        )


class GalleryPublicTest(GalleryTestCase):

    def test_pengunjung_dapat_melihat_galeri(self):
        self.create_gallery()

        response = self.client.get(reverse("gallery:public"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Dokumentasi Kegiatan")


class GalleryAccessTest(GalleryTestCase):

    def test_pengguna_biasa_tidak_bisa_mengelola_galeri(self):
        self.client.force_login(self.normal_user)

        response = self.client.get(reverse("gallery:list"))

        self.assertEqual(response.status_code, 403)

    def test_admin_dapat_membuka_halaman_kelola_galeri(self):
        self.client.force_login(self.admin)

        response = self.client.get(reverse("gallery:list"))

        self.assertEqual(response.status_code, 200)


class GalleryCRUDTest(GalleryTestCase):

    def test_admin_dapat_menambahkan_galeri(self):
        self.client.force_login(self.admin)

        response = self.client.post(
            reverse("gallery:create"),
            {
                "title": "Kegiatan Santunan",
                "image": self.create_test_image(),
                "caption": "Dokumentasi kegiatan santunan anak yatim.",
                "year": 2026,
            }
        )

        self.assertEqual(Gallery.objects.count(), 1)
        self.assertRedirects(
            response,
            reverse("gallery:list"),
            fetch_redirect_response=False
        )

    def test_admin_dapat_mengedit_galeri(self):
        gallery = self.create_gallery()
        self.client.force_login(self.admin)

        response = self.client.post(
            reverse("gallery:update", args=[gallery.pk]),
            {
                "title": "Dokumentasi Terbaru",
                "caption": "Dokumentasi kegiatan terbaru BHAKTI AKSARA.",
                "year": 2026,
            }
        )

        gallery.refresh_from_db()

        self.assertEqual(response.status_code, 302)
        self.assertEqual(gallery.title, "Dokumentasi Terbaru")

    def test_admin_dapat_menghapus_galeri(self):
        gallery = self.create_gallery()
        image_path = gallery.image.path

        self.client.force_login(self.admin)

        response = self.client.post(
            reverse("gallery:delete", args=[gallery.pk])
        )

        self.assertEqual(response.status_code, 302)
        self.assertFalse(Gallery.objects.filter(pk=gallery.pk).exists())
        self.assertFalse(os.path.exists(image_path))

    def test_get_hapus_galeri_tidak_langsung_menghapus(self):
        gallery = self.create_gallery()
        self.client.force_login(self.admin)

        response = self.client.get(
            reverse("gallery:delete", args=[gallery.pk])
        )

        self.assertEqual(response.status_code, 200)
        self.assertTrue(Gallery.objects.filter(pk=gallery.pk).exists())
