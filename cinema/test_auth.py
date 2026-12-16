from datetime import timedelta
from unittest.mock import patch

from django.test import Client, TestCase
from django.urls import reverse
from django.utils import timezone

from .models import Movie, Review, User

PASSWORD = "salajane-parool-123"


class AuthTestData(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user(
            username="mari",
            email="mari@example.com",
            password=PASSWORD,
            first_name="Mari",
            last_name="Maasikas",
            phone_number="+372 5555 5555",
        )

    def post(self, name, data=None):
        return self.client.post(reverse(name), data or {}, content_type="application/json")

    def current_user(self):
        return self.client.get(reverse("auth-me")).json()["user"]


class RegisterTests(AuthTestData):
    def register(self, **changes):
        data = {
            "username": "jaan",
            "email": "jaan@example.com",
            "first_name": "Jaan",
            "last_name": "Tamm",
            "phone_number": "+372 5123 4567",
            "date_of_birth": "1999-05-20",
            "password": "kohvikann-ja-77",
            "password_repeat": "kohvikann-ja-77",
        }
        return self.post("auth-register", {**data, **changes})

    def assertRejected(self, response, field):
        """Vigane väli on vastuses ja kontot ei loodud."""
        self.assertEqual(response.status_code, 400, response.content)
        self.assertEqual(list(response.json()), [field])
        self.assertEqual(User.objects.count(), 1)
        self.assertIsNone(self.current_user())

    def test_creates_account_and_logs_in(self):
        response = self.register()
        self.assertEqual(response.status_code, 201, response.content)
        user = User.objects.get(username="jaan")
        self.assertTrue(user.check_password("kohvikann-ja-77"))
        self.assertTrue(user.password.startswith("pbkdf2_sha256$"))
        self.assertEqual(self.current_user()["username"], "jaan")
        self.assertNotIn("password", response.json()["user"])

    def test_birth_date_is_optional(self):
        self.assertEqual(self.register(date_of_birth=None).status_code, 201)

    def test_other_fields_are_required(self):
        for field in ("username", "email", "first_name", "last_name", "phone_number", "password", "password_repeat"):
            with self.subTest(field=field):
                self.assertRejected(self.register(**{field: ""}), field)

    def test_field_limits(self):
        tomorrow = timezone.localdate() + timedelta(days=1)
        for field, value in (
            ("username", "a" * 256),
            ("phone_number", "5" * 31),
            ("email", "jaan(at)example.com"),
            ("date_of_birth", tomorrow.isoformat()),
        ):
            with self.subTest(field=field):
                self.assertRejected(self.register(**{field: value}), field)
        self.assertEqual(self.register(username="a" * 255, phone_number="5" * 30).status_code, 201)

    def test_weak_passwords_are_rejected(self):
        for name, password in (
            ("7 märki", "kX9-vb2"),
            ("ainult numbrid", "8530174962"),
            ("levinud", "password123"),
            ("kasutajanime sarnane", "jaanitamm1"),
            ("e-posti sarnane", "jaan@example.co"),
        ):
            with self.subTest(name):
                self.assertRejected(
                    self.register(username="jaanitamm", password=password, password_repeat=password), "password"
                )

    def test_password_of_8_characters_is_accepted(self):
        self.assertEqual(self.register(password="kX9-vb2q", password_repeat="kX9-vb2q").status_code, 201)

    def test_passwords_must_match(self):
        self.assertRejected(self.register(password_repeat="midagi-muud-77"), "password_repeat")

    def test_existing_username_is_rejected(self):
        response = self.register(username="mari")
        self.assertRejected(response, "username")
        self.assertEqual(response.json()["username"], ["See kasutajanimi on juba kasutusel."])

    def test_username_taken_at_the_same_moment_is_rejected(self):
        # Kontroll ütleb, et nimi on vaba, aga salvestamisel on see juba võetud
        with patch("rest_framework.validators.qs_exists", return_value=False):
            response = self.register(username="mari")
        self.assertRejected(response, "username")

    def test_cannot_make_yourself_staff(self):
        self.register(is_staff=True, is_superuser=True)
        user = User.objects.get(username="jaan")
        self.assertFalse(user.is_staff or user.is_superuser)


class LoginTests(AuthTestData):
    def test_login_and_logout(self):
        self.assertIsNone(self.current_user())
        self.assertEqual(self.post("auth-login", {"username": "mari", "password": PASSWORD}).status_code, 200)
        self.assertEqual(self.current_user()["email"], "mari@example.com")
        self.assertEqual(self.post("auth-logout").json(), {"user": None})
        self.assertIsNone(self.current_user())

    def test_wrong_username_wrong_password_and_inactive_user_get_same_message(self):
        User.objects.create_user(username="vana", email="vana@example.com", password=PASSWORD, is_active=False)
        for username, password in (("mari", "vale-parool"), ("tundmatu", PASSWORD), ("vana", PASSWORD)):
            with self.subTest(username=username):
                response = self.post("auth-login", {"username": username, "password": password})
                self.assertEqual(response.status_code, 400)
                self.assertEqual(response.json(), {"non_field_errors": ["Vale kasutajanimi või parool."]})
                self.assertIsNone(self.current_user())

    def test_empty_form_shows_error_for_both_fields(self):
        self.assertEqual(set(self.post("auth-login").json()), {"username", "password"})

    def test_logout_when_not_logged_in_is_not_an_error(self):
        self.assertEqual(self.post("auth-logout").status_code, 200)


class CsrfTests(AuthTestData):
    def setUp(self):
        # Tavaline testiklient jätab CSRF-kontrolli vahele
        self.client = Client(enforce_csrf_checks=True)

    def test_post_without_token_is_rejected(self):
        for name in ("auth-register", "auth-login", "auth-logout"):
            with self.subTest(name):
                self.assertEqual(self.post(name, {"username": "mari", "password": PASSWORD}).status_code, 403)

    def test_login_with_token_from_me_works(self):
        self.client.get(reverse("auth-me"))
        response = self.client.post(
            reverse("auth-login"),
            {"username": "mari", "password": PASSWORD},
            content_type="application/json",
            headers={"X-CSRFToken": self.client.cookies["csrftoken"].value},
        )
        self.assertEqual(response.status_code, 200)


class ProfileTests(AuthTestData):
    """Oma andmete muutmine (SRS FR-5.7)."""

    def setUp(self):
        self.client.force_login(self.user)

    def change(self, **data):
        return self.client.patch(reverse("auth-me"), data, content_type="application/json")

    def test_user_can_change_own_data(self):
        data = {
            "first_name": "Maria",
            "last_name": "Mets",
            "email": "maria@example.com",
            "phone_number": "+372 5111 1111",
            "date_of_birth": "2001-02-03",
        }
        response = self.change(**data)
        self.assertEqual(response.status_code, 200, response.content)
        self.assertEqual({name: self.current_user()[name] for name in data}, data)

    def test_birth_date_can_be_removed(self):
        self.change(date_of_birth="2001-02-03")
        self.change(date_of_birth=None)
        self.assertIsNone(self.current_user()["date_of_birth"])

    def test_invalid_values_are_rejected_and_nothing_changes(self):
        before = self.current_user()
        tomorrow = (timezone.localdate() + timedelta(days=1)).isoformat()
        for field, value in (
            ("first_name", ""), ("last_name", ""), ("phone_number", ""), ("phone_number", "5" * 31),
            ("email", "vale"), ("date_of_birth", tomorrow),
        ):
            with self.subTest(field=field, value=value):
                response = self.change(**{"first_name": "Uus", field: value})
                self.assertEqual(response.status_code, 400)
                self.assertEqual(list(response.json()), [field])
        self.assertEqual(self.current_user(), before)

    def test_username_password_and_rights_cannot_be_changed_here(self):
        self.change(username="keegi", password="uus-parool-999", is_staff=True, is_superuser=True)
        self.user.refresh_from_db()
        self.assertEqual(self.user.username, "mari")
        self.assertTrue(self.user.check_password(PASSWORD))
        self.assertFalse(self.user.is_staff or self.user.is_superuser)

    def test_visitor_gets_403(self):
        self.client.logout()
        self.assertEqual(self.change(first_name="Uus").status_code, 403)

    def test_change_needs_csrf_token(self):
        self.client = Client(enforce_csrf_checks=True)
        self.client.force_login(self.user)
        self.assertEqual(self.change(first_name="Uus").status_code, 403)

    def test_new_name_shows_in_reviews(self):
        movie = Movie.objects.create(title="Film", duration_minutes=90)
        Review.objects.create(user=self.user, movie=movie, rating=5)
        url = reverse("review-list")
        self.assertEqual(self.client.get(url, {"movie": movie.id}).json()[0]["author"], "Mari M.")
        self.change(first_name="Maria")
        self.assertEqual(self.client.get(url, {"movie": movie.id}).json()[0]["author"], "Maria M.")
