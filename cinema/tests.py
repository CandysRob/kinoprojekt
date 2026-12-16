from datetime import timedelta
from decimal import Decimal

from django.core.exceptions import ValidationError
from django.db import IntegrityError, connection, transaction
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from .models import BookedSeat, Booking, Cinema, Hall, Movie, News, Review, Screening, Seat, User


class CinemaTestData(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user(
            username="mari",
            email="mari@example.com",
            password="salajane-parool-123",
            first_name="Mari",
            last_name="Maasikas",
            phone_number="+372 5555 5555",
        )
        cls.cinema = Cinema.objects.create(
            name="Kino", street_address="Tänav 1", city="Tallinn", postal_code="01234", country="Eesti"
        )
        cls.hall = Hall.objects.create(cinema=cls.cinema, name="Saal 1", capacity=100)
        cls.seat = Seat.objects.create(hall=cls.hall, row="A", number=1)
        cls.movie = Movie.objects.create(title="Film", duration_minutes=120)
        start = timezone.now()
        cls.screening = Screening.objects.create(
            movie=cls.movie, hall=cls.hall, starts_at=start, ends_at=start + timedelta(hours=2), base_price=Decimal("8.50")
        )


class UserTests(CinemaTestData):
    def test_password_is_stored_as_hash_in_password_hash_column(self):
        with connection.cursor() as cursor:
            cursor.execute('select password_hash from "user" where id = %s', [self.user.pk])
            (stored,) = cursor.fetchone()
        self.assertNotIn("salajane-parool-123", stored)
        self.assertTrue(self.user.check_password("salajane-parool-123"))


class ConstraintTests(CinemaTestData):
    def test_seat_is_unique_in_hall(self):
        with self.assertRaises(IntegrityError), transaction.atomic():
            Seat.objects.create(hall=self.hall, row="A", number=1)

    def test_seat_can_be_booked_once_per_screening(self):
        booking = Booking.objects.create(user=self.user, screening=self.screening, total=Decimal("17.00"))
        BookedSeat.objects.create(booking=booking, screening=self.screening, seat=self.seat, price=Decimal("8.50"))
        with self.assertRaises(IntegrityError), transaction.atomic():
            BookedSeat.objects.create(booking=booking, screening=self.screening, seat=self.seat, price=Decimal("8.50"))

    def test_double_booking_fails_validation(self):
        booking = Booking.objects.create(user=self.user, screening=self.screening, total=Decimal("8.50"))
        BookedSeat.objects.create(booking=booking, screening=self.screening, seat=self.seat, price=Decimal("8.50"))
        duplicate = BookedSeat(booking=booking, screening=self.screening, seat=self.seat, price=Decimal("8.50"))
        with self.assertRaisesMessage(ValidationError, "See koht on sellel seansil juba broneeritud."):
            duplicate.full_clean()

    def test_screening_must_end_after_start(self):
        start = timezone.now()
        with self.assertRaises(IntegrityError), transaction.atomic():
            Screening.objects.create(
                movie=self.movie, hall=self.hall, starts_at=start, ends_at=start, base_price=Decimal("8.50")
            )

    def test_review_rating_must_be_between_1_and_5(self):
        for rating in (0, 6):
            with self.subTest(rating=rating), self.assertRaises(IntegrityError), transaction.atomic():
                Review.objects.create(user=self.user, movie=self.movie, rating=rating)

    def test_review_rating_can_be_empty(self):
        review = Review(user=self.user, movie=self.movie, rating=None)
        review.full_clean()
        review.save()

    def test_database_defaults_are_set(self):
        booking = Booking.objects.create(user=self.user, screening=self.screening, total=Decimal("8.50"))
        booking.refresh_from_db()
        self.assertEqual(booking.status, "ootel")
        self.assertIsNotNone(booking.created_at)
        self.assertEqual(self.hall.screen_type, "2D")


class ScreeningOverlapTests(CinemaTestData):
    """Ühes saalis ei tohi seansid kattuda (FR-2.10). Olemasolev seanss kestab self.start kuni self.end."""

    message = "Selles saalis on sel ajal juba teine seanss."

    def setUp(self):
        self.start = self.screening.starts_at
        self.end = self.screening.ends_at

    def build(self, starts_at, ends_at, hall=None):
        return Screening(
            movie=self.movie, hall=hall or self.hall, starts_at=starts_at, ends_at=ends_at, base_price=Decimal("8.50")
        )

    def test_overlapping_screening_is_rejected(self):
        minute = timedelta(minutes=1)
        cases = {
            "sama aeg": (self.start, self.end),
            "algab eelmise ajal": (self.end - minute, self.end + timedelta(hours=1)),
            "lõpeb järgmise ajal": (self.start - timedelta(hours=1), self.start + minute),
            "teise seansi sees": (self.start + minute, self.end - minute),
            "katab teise seansi": (self.start - minute, self.end + minute),
        }
        for name, (starts_at, ends_at) in cases.items():
            with self.subTest(name):
                with self.assertRaisesMessage(ValidationError, self.message):
                    self.build(starts_at, ends_at).full_clean()
                # andmebaas keeldub ka siis, kui valideerimine jäetakse vahele
                with self.assertRaises(IntegrityError), transaction.atomic():
                    self.build(starts_at, ends_at).save()

    def test_screening_can_start_exactly_when_previous_ends(self):
        for starts_at, ends_at in (
            (self.end, self.end + timedelta(hours=2)),
            (self.start - timedelta(hours=2), self.start),
        ):
            with self.subTest(starts_at=starts_at):
                screening = self.build(starts_at, ends_at)
                screening.full_clean()
                screening.save()

    def test_other_hall_can_have_screening_at_same_time(self):
        other_hall = Hall.objects.create(cinema=self.cinema, name="Saal 2", capacity=50)
        screening = self.build(self.start, self.end, hall=other_hall)
        screening.full_clean()
        screening.save()

    def test_screening_does_not_overlap_with_itself(self):
        self.screening.ends_at = self.end + timedelta(minutes=10)
        self.screening.full_clean()
        self.screening.save()

    def test_moving_screening_onto_another_is_rejected(self):
        later = self.build(self.end, self.end + timedelta(hours=2))
        later.save()
        later.starts_at = self.end - timedelta(minutes=1)
        with self.assertRaisesMessage(ValidationError, self.message):
            later.full_clean()


class HealthTests(TestCase):
    def test_health_reports_database_ok(self):
        response = self.client.get(reverse("health"))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"status": "ok", "database": "ok"})


class AdminTests(CinemaTestData):
    def login_admin(self):
        admin = User.objects.create_superuser(
            username="admin",
            email="admin@example.com",
            password="admin-parool-123",
            first_name="Admin",
            last_name="Kasutaja",
            phone_number="+372 5000 0000",
        )
        self.client.force_login(admin)

    def test_admin_pages_load(self):
        self.login_admin()
        for name in ("user", "cinema", "hall", "seat", "movie", "genre", "screening", "booking", "payment", "review", "news"):
            for page in ("changelist", "add"):
                url = reverse(f"admin:cinema_{name}_{page}")
                with self.subTest(url=url):
                    self.assertEqual(self.client.get(url).status_code, 200)
        url = reverse("admin:cinema_user_change", args=[self.user.pk])
        self.assertEqual(self.client.get(url).status_code, 200)

    def test_creation_time_is_filled_in_automatically(self):
        self.login_admin()
        response = self.client.post(reverse("admin:cinema_news_add"), {"title": "Mustand", "body": "Tekst"})
        self.assertEqual(response.status_code, 302)
        news = News.objects.get()
        self.assertIsNone(news.published_at)
        self.assertLess(timezone.now() - news.created_at, timedelta(minutes=1))

    def add_screening(self, starts_at, ends_at):
        """Saadab admini seansi lisamise vormi."""
        starts_at, ends_at = timezone.localtime(starts_at), timezone.localtime(ends_at)
        data = {
            "movie": self.movie.pk,
            "hall": self.hall.pk,
            "starts_at_0": starts_at.strftime("%Y-%m-%d"),
            "starts_at_1": starts_at.strftime("%H:%M:%S"),
            "ends_at_0": ends_at.strftime("%Y-%m-%d"),
            "ends_at_1": ends_at.strftime("%H:%M:%S"),
            "base_price": "8.50",
        }
        return self.client.post(reverse("admin:cinema_screening_add"), data)

    def test_admin_shows_error_for_invalid_screening_times(self):
        self.login_admin()
        start = self.screening.starts_at
        hour = timedelta(hours=1)
        day = timedelta(days=1)
        cases = (
            # (algus, lõpp, veateade)
            (start + hour, start + 3 * hour, "Selles saalis on sel ajal juba teine seanss."),
            (start + day, start + day, "Seansi lõpp peab olema pärast algust."),
            (start + day, start + day - hour, "Seansi lõpp peab olema pärast algust."),
        )
        for starts_at, ends_at, message in cases:
            with self.subTest(message=message, ends_at=ends_at):
                response = self.add_screening(starts_at, ends_at)
                self.assertContains(response, message, count=1)
        self.assertEqual(Screening.objects.count(), 1)

        self.assertEqual(self.add_screening(start + day, start + day + hour).status_code, 302)
        self.assertEqual(Screening.objects.count(), 2)
