"""Tests de recette automatisés de l'API KANYEL.

Lancer avec :  python manage.py test content

Couvre : santé de l'API, contenus publics, connexion / déconnexion, jetons
hachés, rôles, politique de mot de passe, protection des CV, validation des
fichiers téléversés, formulaires publics et chiffrement des sauvegardes.
"""

import base64
import io
import os
import shutil
import tempfile
import zipfile
from pathlib import Path

from django.contrib.auth.models import User
from django.core.cache import cache
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from rest_framework.test import APIClient

from .models import AdminProfile, AdminToken, ContactMessage, JobApplication

TEST_PASSWORD = "Tres-Long-Mot-De-Passe-2026"

_MEDIA_ROOT = Path(tempfile.mkdtemp(prefix="kanyel-test-media-"))

# Cache en mémoire : les tests ne partagent pas les compteurs anti-abus du serveur.
TEST_CACHES = {"default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache"}}


def _docx_bytes(with_macro=False):
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        archive.writestr("word/document.xml", "<document/>")
        if with_macro:
            archive.writestr("word/vbaProject.bin", "macro")
    return buffer.getvalue()


@override_settings(MEDIA_ROOT=_MEDIA_ROOT, CACHES=TEST_CACHES, ALLOWED_HOSTS=["testserver"])
class BaseApiTestCase(TestCase):
    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        shutil.rmtree(_MEDIA_ROOT, ignore_errors=True)

    def setUp(self):
        cache.clear()
        self.client = APIClient()

    def make_admin(self, username="admin_test", role=AdminProfile.ROLE_FULL):
        user = User.objects.create_user(username, password=TEST_PASSWORD)
        AdminProfile.objects.create(user=user, role=role)
        return user

    def login(self, username="admin_test", password=TEST_PASSWORD):
        return self.client.post("/api/auth/login/", {"username": username, "password": password}, format="json")

    def authenticate(self, username="admin_test"):
        response = self.login(username)
        self.assertEqual(response.status_code, 200, response.content)
        self.client.credentials(HTTP_AUTHORIZATION="Token " + response.json()["token"])
        return response.json()["token"]


class HealthAndPublicContentTests(BaseApiTestCase):
    def test_health(self):
        response = self.client.get("/api/health/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["status"], "ok")

    def test_public_endpoints(self):
        for url in ["/api/settings/", "/api/departments/", "/api/properties/", "/api/realisations/",
                    "/api/articles/", "/api/faqs/", "/api/testimonials/", "/api/jobs/"]:
            with self.subTest(url=url):
                self.assertEqual(self.client.get(url).status_code, 200)

    def test_private_lists_require_login(self):
        for url in ["/api/messages/", "/api/job-applications/", "/api/quote-requests/",
                    "/api/newsletter-subscribers/", "/api/admin-users/"]:
            with self.subTest(url=url):
                self.assertEqual(self.client.get(url).status_code, 401)


class AuthenticationTests(BaseApiTestCase):
    def setUp(self):
        super().setUp()
        self.user = self.make_admin()

    def test_wrong_password_rejected(self):
        self.assertEqual(self.login(password="mauvais").status_code, 400)

    def test_login_logout_cycle(self):
        token = self.authenticate()
        self.assertEqual(self.client.get("/api/messages/").status_code, 200)
        self.assertEqual(self.client.post("/api/auth/logout/").status_code, 204)
        self.client.credentials(HTTP_AUTHORIZATION="Token " + token)
        self.assertEqual(self.client.get("/api/messages/").status_code, 401)

    def test_token_stored_hashed(self):
        token = self.authenticate()
        stored = AdminToken.objects.get(user=self.user).key_hash
        self.assertNotEqual(stored, token)
        # L'empreinte stockée ne peut pas servir de jeton.
        self.client.credentials(HTTP_AUTHORIZATION="Token " + stored)
        self.assertEqual(self.client.get("/api/messages/").status_code, 401)

    def test_inactive_user_token_rejected(self):
        self.authenticate()
        self.user.is_active = False
        self.user.save()
        self.assertEqual(self.client.get("/api/messages/").status_code, 401)

    def test_weak_password_refused(self):
        self.authenticate()
        response = self.client.post(
            "/api/auth/change-password/",
            {"current_password": TEST_PASSWORD, "new_password": "admin1234"}, format="json",
        )
        self.assertEqual(response.status_code, 400)

    def test_password_change_revokes_old_sessions(self):
        old_token = self.authenticate()
        response = self.client.post(
            "/api/auth/change-password/",
            {"current_password": TEST_PASSWORD, "new_password": "Une-Autre-Phrase-Longue-77"}, format="json",
        )
        self.assertEqual(response.status_code, 200)
        self.client.credentials(HTTP_AUTHORIZATION="Token " + old_token)
        self.assertEqual(self.client.get("/api/messages/").status_code, 401)
        self.client.credentials(HTTP_AUTHORIZATION="Token " + response.json()["token"])
        self.assertEqual(self.client.get("/api/messages/").status_code, 200)

    def test_login_throttled(self):
        codes = [self.login(password="mauvais").status_code for _ in range(6)]
        self.assertEqual(codes[-1], 429)


class RoleTests(BaseApiTestCase):
    def test_reception_role_limits(self):
        self.make_admin("accueil", role=AdminProfile.ROLE_RECEPTION)
        self.authenticate("accueil")
        self.assertEqual(self.client.get("/api/messages/").status_code, 200)
        self.assertEqual(self.client.get("/api/newsletter-subscribers/").status_code, 403)
        self.assertEqual(self.client.get("/api/admin-users/").status_code, 403)


class ProtectedMediaTests(BaseApiTestCase):
    def setUp(self):
        super().setUp()
        cv_dir = _MEDIA_ROOT / "applications" / "cv"
        cv_dir.mkdir(parents=True, exist_ok=True)
        (cv_dir / "secret.pdf").write_bytes(b"%PDF-1.4 confidentiel")
        (_MEDIA_ROOT / "gallery").mkdir(exist_ok=True)
        (_MEDIA_ROOT / "gallery" / "photo.jpg").write_bytes(b"image")

    def test_cv_not_public(self):
        variants = [
            "/media/applications/cv/secret.pdf",
            "/media//applications/cv/secret.pdf",
            "/media/./applications/cv/secret.pdf",
            "/media/gallery/../applications/cv/secret.pdf",
            "/media/Applications/cv/secret.pdf",
        ]
        for url in variants:
            with self.subTest(url=url):
                self.assertIn(self.client.get(url).status_code, (400, 401, 404))

    def test_cv_available_to_admin(self):
        self.make_admin()
        self.authenticate()
        self.assertEqual(self.client.get("/media/applications/cv/secret.pdf").status_code, 200)

    def test_public_image_served(self):
        self.assertEqual(self.client.get("/media/gallery/photo.jpg").status_code, 200)


class PublicFormTests(BaseApiTestCase):
    def test_contact_form(self):
        response = self.client.post("/api/contact/", {
            "name": "Test", "email": "test@example.com", "phone": "0102030405", "message": "Bonjour",
        }, format="json")
        self.assertEqual(response.status_code, 201, response.content)
        self.assertEqual(ContactMessage.objects.count(), 1)

    def test_honeypot_discards_bots(self):
        response = self.client.post("/api/contact/", {
            "name": "Bot", "email": "bot@example.com", "phone": "0", "message": "spam", "website": "http://spam",
        }, format="json")
        self.assertEqual(response.status_code, 201)
        self.assertEqual(ContactMessage.objects.count(), 0)

    def _apply(self, name, content):
        return self.client.post("/api/applications/", {
            "full_name": "Candidat Test", "email": "candidat@example.com", "phone": "0102030405",
            "cv": SimpleUploadedFile(name, content),
        }, format="multipart")

    def test_valid_cv_accepted_with_random_name(self):
        response = self._apply("Mon CV.pdf", b"%PDF-1.4 contenu")
        self.assertEqual(response.status_code, 201, response.content)
        stored = JobApplication.objects.get().cv.name
        self.assertTrue(stored.startswith("applications/cv/"))
        self.assertNotIn("Mon CV", stored)

    def test_docx_accepted(self):
        self.assertEqual(self._apply("cv.docx", _docx_bytes()).status_code, 201)

    def test_dangerous_files_rejected(self):
        cases = {
            "faux.pdf": b"<html><script>alert(1)</script></html>",
            "script.pdf": b"%PDF-1.4 /JavaScript (alert)",
            "macro.docx": _docx_bytes(with_macro=True),
            "virus.exe": b"MZ",
        }
        for name, content in cases.items():
            with self.subTest(file=name):
                self.assertEqual(self._apply(name, content).status_code, 400)
        self.assertEqual(JobApplication.objects.count(), 0)


class BackupEncryptionTests(TestCase):
    def test_round_trip_and_wrong_key(self):
        from cryptography.exceptions import InvalidTag

        from .backup_crypto import decrypt_file, encrypt_file

        key = os.urandom(32)
        with tempfile.TemporaryDirectory() as tmp:
            src, enc, out = Path(tmp, "a.zip"), Path(tmp, "a.zip.enc"), Path(tmp, "b.zip")
            payload = os.urandom(5 * 1024 * 1024)  # plusieurs blocs
            src.write_bytes(payload)
            encrypt_file(src, enc, key)
            self.assertNotIn(payload[:64], enc.read_bytes())
            decrypt_file(enc, out, key)
            self.assertEqual(out.read_bytes(), payload)
            with self.assertRaises(InvalidTag):
                decrypt_file(enc, Path(tmp, "c.zip"), os.urandom(32))

    def test_key_format(self):
        from .backup_crypto import generate_key

        self.assertEqual(len(base64.urlsafe_b64decode(generate_key())), 32)


class VideoTests(BaseApiTestCase):
    YT = "https://youtu.be/dQw4w9WgXcQ"

    def setUp(self):
        super().setUp()
        from .models import Article, Department, Property, Realisation

        self.department = Department.objects.create(slug="lotissement-test", title_fr="Lotissement", title_en="Plots")
        self.realisation = Realisation.objects.create(title_fr="Chantier test", title_en="Test site")
        self.article = Article.objects.create(title_fr="Inauguration", title_en="Opening")
        self.property = Property.objects.create(title_fr="Villa test", title_en="Test villa")

    def test_youtube_link_formats(self):
        from .validators import extract_youtube_id

        valid = [
            "https://www.youtube.com/watch?v=dQw4w9WgXcQ",
            "https://youtube.com/watch?v=dQw4w9WgXcQ&t=42s",
            "https://youtu.be/dQw4w9WgXcQ?si=abc",
            "https://www.youtube.com/shorts/dQw4w9WgXcQ",
            "https://m.youtube.com/watch?v=dQw4w9WgXcQ",
            "https://www.youtube-nocookie.com/embed/dQw4w9WgXcQ",
        ]
        for url in valid:
            with self.subTest(url=url):
                self.assertEqual(extract_youtube_id(url), "dQw4w9WgXcQ")
        invalid = [
            "https://vimeo.com/123456",
            "https://youtube.com.evil.example/watch?v=dQw4w9WgXcQ",
            "javascript:alert(1)",
            "https://www.youtube.com/watch?v=trop-court",
            "https://www.youtube.com/@kanyel",
        ]
        for url in invalid:
            with self.subTest(url=url):
                self.assertIsNone(extract_youtube_id(url))

    def test_every_section(self):
        self.make_admin()
        self.authenticate()
        cases = [
            ({"section": "home"}, "Page d'accueil"),
            ({"section": "department", "department": "lotissement-test"}, "Activité : Lotissement"),
            ({"section": "realisation", "realisation": self.realisation.pk}, "Réalisation : Chantier test"),
            ({"section": "article", "article": self.article.slug}, "Actualité : Inauguration"),
            ({"section": "property", "property": self.property.pk}, "Bien immobilier : Villa test"),
        ]
        for extra, label in cases:
            with self.subTest(section=extra["section"]):
                response = self.client.post("/api/videos/", {"url": self.YT, **extra}, format="json")
                self.assertEqual(response.status_code, 201, response.content)
                self.assertEqual(response.json()["target_label"], label)
                self.assertEqual(response.json()["youtube_id"], "dQw4w9WgXcQ")
        self.client.credentials()
        self.assertEqual(len(self.client.get("/api/videos/").json()), 5)

    def test_target_required_and_other_targets_cleared(self):
        self.make_admin()
        self.authenticate()
        response = self.client.post("/api/videos/", {"url": self.YT, "section": "realisation"}, format="json")
        self.assertEqual(response.status_code, 400)
        self.assertIn("realisation", response.json())
        # Une vidéo d'accueil ne garde pas d'activité rattachée par erreur.
        response = self.client.post("/api/videos/", {
            "url": self.YT, "section": "home", "department": "lotissement-test",
        }, format="json")
        self.assertEqual(response.status_code, 201)
        self.assertIsNone(response.json()["department"])

    def test_invalid_link_rejected(self):
        self.make_admin()
        self.authenticate()
        response = self.client.post("/api/videos/", {"url": "https://vimeo.com/123456", "section": "home"}, format="json")
        self.assertEqual(response.status_code, 400)

    def test_unpublished_hidden_and_anonymous_cannot_write(self):
        from .models import Video

        Video.objects.create(section="home", url=self.YT, is_published=False)
        self.assertEqual(self.client.get("/api/videos/").json(), [])
        response = self.client.post("/api/videos/", {"url": self.YT, "section": "home"}, format="json")
        self.assertEqual(response.status_code, 401)

    def test_reception_role_cannot_manage_videos(self):
        self.make_admin("accueil", role=AdminProfile.ROLE_RECEPTION)
        self.authenticate("accueil")
        response = self.client.post("/api/videos/", {"url": self.YT, "section": "home"}, format="json")
        self.assertEqual(response.status_code, 403)
