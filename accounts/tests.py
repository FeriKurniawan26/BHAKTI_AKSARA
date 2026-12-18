
from django.test import TestCase
from django.urls import reverse
from django.contrib.auth.models import User

from articles.models import Article, Category


class AccountRegistrationTests(TestCase):
    """Pengujian registrasi akun pengguna."""

    def setUp(self):
        self.register_url = reverse("accounts:register")

    def test_register_page_accessible(self):
        response = self.client.get(self.register_url)

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "accounts/register.html")

    def test_user_can_register_successfully(self):
        response = self.client.post(
            self.register_url,
            {
                "username": "pengguna1",
                "first_name": "Pengguna",
                "last_name": "Pertama",
                "email": "pengguna1@example.com",
                "password1": "KuatPassword123!",
                "password2": "KuatPassword123!",
            }
        )

        user = User.objects.get(username="pengguna1")

        self.assertEqual(response.status_code, 302)
        self.assertRedirects(
            response,
            reverse("accounts:dashboard")
        )

        self.assertFalse(user.is_staff)
        self.assertFalse(user.is_superuser)
        self.assertTrue(user.is_active)

        self.assertTrue(
            "_auth_user_id" in self.client.session
        )

    def test_register_with_duplicate_email(self):
        User.objects.create_user(
            username="pengguna_lama",
            email="sama@example.com",
            password="Password123!"
        )

        response = self.client.post(
            self.register_url,
            {
                "username": "pengguna_baru",
                "first_name": "Pengguna",
                "last_name": "Baru",
                "email": "SAMA@example.com",
                "password1": "KuatPassword123!",
                "password2": "KuatPassword123!",
            }
        )

        self.assertEqual(response.status_code, 200)
        self.assertFalse(
            User.objects.filter(username="pengguna_baru").exists()
        )

    def test_register_with_invalid_password_confirmation(self):
        response = self.client.post(
            self.register_url,
            {
                "username": "pengguna2",
                "first_name": "Pengguna",
                "last_name": "Kedua",
                "email": "pengguna2@example.com",
                "password1": "KuatPassword123!",
                "password2": "PasswordBerbeda123!",
            }
        )

        self.assertEqual(response.status_code, 200)
        self.assertFalse(
            User.objects.filter(username="pengguna2").exists()
        )

    def test_authenticated_user_cannot_access_register(self):
        user = User.objects.create_user(
            username="pengguna_login",
            password="Password123!"
        )

        self.client.force_login(user)

        response = self.client.get(self.register_url)

        self.assertRedirects(
            response,
            reverse("accounts:dashboard")
        )


class AccountLoginTests(TestCase):
    """Pengujian sistem login."""

    def setUp(self):
        self.login_url = reverse("accounts:login")

        self.user = User.objects.create_user(
            username="pengguna_login",
            email="login@example.com",
            password="Password123!"
        )

    def test_login_page_accessible(self):
        response = self.client.get(self.login_url)

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "accounts/login.html")

    def test_user_can_login_successfully(self):
        response = self.client.post(
            self.login_url,
            {
                "username": "pengguna_login",
                "password": "Password123!",
            }
        )

        self.assertRedirects(
            response,
            reverse("accounts:dashboard")
        )

        self.assertTrue(
            "_auth_user_id" in self.client.session
        )

    def test_login_with_wrong_password(self):
        response = self.client.post(
            self.login_url,
            {
                "username": "pengguna_login",
                "password": "PasswordSalah123!",
            }
        )

        self.assertEqual(response.status_code, 200)

        self.assertFalse(
            "_auth_user_id" in self.client.session
        )

    def test_authenticated_user_cannot_access_login(self):
        self.client.force_login(self.user)

        response = self.client.get(self.login_url)

        self.assertRedirects(
            response,
            reverse("accounts:dashboard")
        )

    def test_external_next_url_is_rejected(self):
        response = self.client.post(
            self.login_url,
            {
                "username": "pengguna_login",
                "password": "Password123!",
                "next": "https://example.com",
            }
        )

        self.assertRedirects(
            response,
            reverse("accounts:dashboard")
        )


class AccountDashboardTests(TestCase):
    """Pengujian dashboard dan pembatasan hak akses."""

    def setUp(self):
        self.dashboard_url = reverse("accounts:dashboard")

        self.user = User.objects.create_user(
            username="anggota",
            password="Password123!"
        )

        self.other_user = User.objects.create_user(
            username="anggota_lain",
            password="Password123!"
        )

        self.admin = User.objects.create_superuser(
            username="administrator",
            email="admin@example.com",
            password="AdminPassword123!"
        )

        self.category = Category.objects.create(
            name="Kegiatan Sosial"
        )

        self.user_article = Article.objects.create(
            title="Artikel Milik Anggota",
            category=self.category,
            author=self.user,
            content="Isi artikel milik anggota.",
            status="draft"
        )

        self.other_article = Article.objects.create(
            title="Artikel Milik Anggota Lain",
            category=self.category,
            author=self.other_user,
            content="Isi artikel milik anggota lain.",
            status="draft"
        )

    def test_anonymous_user_cannot_access_dashboard(self):
        response = self.client.get(self.dashboard_url)

        self.assertRedirects(
            response,
            f"{self.login_url_with_next()}"
        )

    def login_url_with_next(self):
        from django.utils.http import urlencode

        login_url = reverse("accounts:login")
        query = urlencode({"next": self.dashboard_url})

        return f"{login_url}?{query}"

    def test_regular_user_can_access_dashboard(self):
        self.client.force_login(self.user)

        response = self.client.get(self.dashboard_url)

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(
            response,
            "accounts/dashboard.html"
        )

        self.assertFalse(response.context["is_admin"])

    def test_regular_user_only_sees_own_articles(self):
        self.client.force_login(self.user)

        response = self.client.get(self.dashboard_url)

        articles = response.context["articles"]

        self.assertEqual(articles.count(), 1)
        self.assertEqual(
            articles.first(),
            self.user_article
        )

    def test_admin_can_see_all_articles(self):
        self.client.force_login(self.admin)

        response = self.client.get(self.dashboard_url)

        articles = response.context["articles"]

        self.assertEqual(articles.count(), 2)
        self.assertTrue(response.context["is_admin"])


class AccountLogoutTests(TestCase):
    """Pengujian sistem logout."""

    def setUp(self):
        self.logout_url = reverse("accounts:logout")

        self.user = User.objects.create_user(
            username="pengguna_logout",
            password="Password123!"
        )

    def test_logout_requires_login(self):
        response = self.client.post(self.logout_url)

        self.assertRedirects(
            response,
            f"{reverse('accounts:login')}?next={self.logout_url}"
        )

    def test_logout_rejects_get_method(self):
        self.client.force_login(self.user)

        response = self.client.get(self.logout_url)

        self.assertEqual(response.status_code, 405)

    def test_user_can_logout_successfully(self):
        self.client.force_login(self.user)

        response = self.client.post(self.logout_url)

        self.assertRedirects(
            response,
            reverse("accounts:login")
        )

        self.assertFalse(
            "_auth_user_id" in self.client.session
        )
