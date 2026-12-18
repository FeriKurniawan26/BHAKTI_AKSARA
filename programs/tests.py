
from django.test import TestCase
from django.urls import reverse
from django.contrib.auth.models import User

from .models import Program


class ProgramModelTest(TestCase):
    """Pengujian model Program."""

    def setUp(self):
        self.program = Program.objects.create(
            name="Santunan Anak Yatim dan Dhuafa",
            description="Program kegiatan sosial untuk membantu anak yatim dan dhuafa.",
            target="Masyarakat yang membutuhkan",
            year=2027,
            status="planned",
        )

    def test_program_berhasil_dibuat(self):
        self.assertEqual(
            self.program.name,
            "Santunan Anak Yatim dan Dhuafa"
        )
        self.assertEqual(self.program.year, 2027)
        self.assertEqual(self.program.status, "planned")

    def test_slug_dibuat_otomatis(self):
        self.assertTrue(self.program.slug)
        self.assertEqual(
            self.program.slug,
            "santunan-anak-yatim-dan-dhuafa"
        )

    def test_slug_tidak_bentrok(self):
        program_kedua = Program.objects.create(
            name="Santunan Anak Yatim dan Dhuafa",
            description="Program santunan kedua untuk pengujian.",
            year=2028,
            status="planned",
        )

        self.assertNotEqual(
            self.program.slug,
            program_kedua.slug
        )

    def test_str_program(self):
        self.assertEqual(
            str(self.program),
            "Santunan Anak Yatim dan Dhuafa"
        )


class ProgramAccessTest(TestCase):
    """Pengujian hak akses halaman program."""

    def setUp(self):
        self.admin = User.objects.create_user(
            username="admin_program",
            password="PasswordAdmin123!",
            is_staff=True,
        )

        self.normal_user = User.objects.create_user(
            username="anggota",
            password="PasswordAnggota123!",
            is_staff=False,
            is_superuser=False,
        )

        self.program = Program.objects.create(
            name="Program Pengabdian Masyarakat",
            description="Kegiatan pengabdian untuk masyarakat sekitar.",
            target="Masyarakat Desa Sroyo",
            year=2027,
            status="planned",
        )

    def test_pengunjung_diarahkan_ke_login(self):
        response = self.client.get(
            reverse("programs:list")
        )

        self.assertEqual(response.status_code, 302)
        self.assertIn(
            "/accounts/login/",
            response.url
        )

    def test_pengguna_biasa_tidak_bisa_mengelola_program(self):
        self.client.force_login(self.normal_user)

        response = self.client.get(
            reverse("programs:list")
        )

        self.assertEqual(response.status_code, 403)

    def test_admin_bisa_membuka_daftar_program(self):
        self.client.force_login(self.admin)

        response = self.client.get(
            reverse("programs:list")
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, self.program.name)

    def test_admin_bisa_membuka_form_tambah(self):
        self.client.force_login(self.admin)

        response = self.client.get(
            reverse("programs:create")
        )

        self.assertEqual(response.status_code, 200)

    def test_admin_bisa_membuka_form_edit(self):
        self.client.force_login(self.admin)

        response = self.client.get(
            reverse(
                "programs:update",
                args=[self.program.slug]
            )
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, self.program.name)

    def test_admin_bisa_membuka_konfirmasi_hapus(self):
        self.client.force_login(self.admin)

        response = self.client.get(
            reverse(
                "programs:delete",
                args=[self.program.slug]
            )
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, self.program.name)


class ProgramCRUDTest(TestCase):
    """Pengujian tambah, edit, dan hapus program."""

    def setUp(self):
        self.admin = User.objects.create_user(
            username="admin_crud",
            password="PasswordAdmin123!",
            is_staff=True,
        )

        self.client.force_login(self.admin)

        self.program = Program.objects.create(
            name="Kegiatan Bakti Sosial",
            description="Kegiatan sosial untuk membantu masyarakat.",
            target="Warga sekitar",
            year=2027,
            status="planned",
        )

    def test_admin_bisa_menambahkan_program(self):
        response = self.client.post(
            reverse("programs:create"),
            {
                "name": "Pelatihan Keterampilan Pemuda",
                "description": "Program pelatihan keterampilan bagi generasi muda.",
                "target": "Pemuda Desa Sroyo",
                "year": 2027,
                "status": "planned",
            },
        )

        self.assertEqual(response.status_code, 302)

        self.assertTrue(
            Program.objects.filter(
                name="Pelatihan Keterampilan Pemuda"
            ).exists()
        )

    def test_admin_bisa_memperbarui_program(self):
        response = self.client.post(
            reverse(
                "programs:update",
                args=[self.program.slug]
            ),
            {
                "name": "Kegiatan Bakti Sosial Terpadu",
                "description": "Kegiatan sosial terpadu untuk masyarakat.",
                "target": "Seluruh masyarakat",
                "year": 2028,
                "status": "ongoing",
            },
        )

        self.assertEqual(response.status_code, 302)

        self.program.refresh_from_db()

        self.assertEqual(
            self.program.name,
            "Kegiatan Bakti Sosial Terpadu"
        )
        self.assertEqual(self.program.year, 2028)
        self.assertEqual(self.program.status, "ongoing")

    def test_admin_bisa_menghapus_program(self):
        program_slug = self.program.slug

        response = self.client.post(
            reverse(
                "programs:delete",
                args=[program_slug]
            )
        )

        self.assertEqual(response.status_code, 302)

        self.assertFalse(
            Program.objects.filter(
                slug=program_slug
            ).exists()
        )

    def test_get_hapus_tidak_langsung_menghapus_program(self):
        response = self.client.get(
            reverse(
                "programs:delete",
                args=[self.program.slug]
            )
        )

        self.assertEqual(response.status_code, 200)

        self.assertTrue(
            Program.objects.filter(
                pk=self.program.pk
            ).exists()
        )
