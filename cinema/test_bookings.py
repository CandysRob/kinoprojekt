from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from decimal import Decimal
from threading import Barrier

from django.db import connection
from django.test import Client, TransactionTestCase
from django.urls import reverse
from django.utils import timezone

from .models import BookedSeat, Booking, Cinema, Hall, Movie, Screening, Seat, User
from .test_api import ApiTestData

SEAT_TAKEN = "See koht on sellel seansil juba broneeritud."


def create_user(username):
    return User.objects.create_user(
        username, f"{username}@example.com", "parool123", first_name=username.title(), last_name="Tamm", phone_number="+372 5555 5555"
    )


class BookingTestData(ApiTestData):
    @classmethod
    def setUpTestData(cls):
        super().setUpTestData()
        cls.mari = create_user("mari")
        cls.jaan = create_user("jaan")
        cls.seats = [Seat.objects.create(hall=cls.hall, row="A", number=number) for number in range(1, 13)]
        cls.other_hall = Hall.objects.create(cinema=cls.cinema, name="Saal 2", capacity=1)
        cls.other_hall_seat = Seat.objects.create(hall=cls.other_hall, row="A", number=1)

    def setUp(self):
        self.client.force_login(self.mari)

    def book(self, seats, screening=None, client=None):
        data = {"screening": (screening or self.screening).id, "seats": [seat.id for seat in seats]}
        return (client or self.client).post(reverse("booking-list"), data, content_type="application/json")

    def assertNothingSaved(self):
        self.assertEqual(Booking.objects.count(), 0)
        self.assertEqual(BookedSeat.objects.count(), 0)


class CreateBookingTests(BookingTestData):
    """SRS FR-6.1, FR-6.2 (API osa) ja FR-6.4."""

    def test_saves_booking_and_one_row_per_seat(self):
        response = self.book(self.seats[:2])
        self.assertEqual(response.status_code, 201, response.content)

        booking = Booking.objects.get()
        self.assertEqual((booking.user, booking.screening, booking.status), (self.mari, self.screening, "ootel"))
        self.assertEqual(booking.total, Decimal("19.00"))
        self.assertLess(timezone.now() - booking.created_at, timedelta(minutes=1))
        rows = booking.seats.order_by("seat_id").values_list("seat_id", "screening_id", "price")
        self.assertEqual(list(rows), [(seat.id, self.screening.id, Decimal("9.50")) for seat in self.seats[:2]])

    def test_response_describes_the_booking(self):
        data = self.book([self.seats[2], self.seats[0]]).json()
        self.assertEqual((data["status"], data["total"]), ("ootel", "19.00"))
        self.assertEqual(data["screening"]["movie"]["title"], "Põhjatäht")
        self.assertEqual(data["screening"]["cinema"]["name"], "Kino Täht")
        self.assertEqual([(s["row"], s["number"], s["price"]) for s in data["seats"]], [("A", 1, "9.50"), ("A", 3, "9.50")])

    def test_client_cannot_set_price_status_or_user(self):
        data = {
            "screening": self.screening.id, "seats": [self.seats[0].id],
            "total": "0.01", "price": "0.01", "status": "makstud", "user": self.jaan.id,
        }
        self.client.post(reverse("booking-list"), data, content_type="application/json")
        booking = Booking.objects.get()
        self.assertEqual((booking.user, booking.status, booking.total), (self.mari, "ootel", Decimal("9.50")))

    def test_seat_count_limits(self):
        for count, expected in [(0, 400), (11, 400), (10, 201)]:
            with self.subTest(count=count):
                self.assertEqual(self.book(self.seats[:count]).status_code, expected)
        self.assertEqual(Booking.objects.count(), 1)

    def test_invalid_seats_are_rejected(self):
        for name, seats in {
            "teise saali koht": [self.seats[0], self.other_hall_seat],
            "sama koht kaks korda": [self.seats[0], self.seats[0]],
        }.items():
            with self.subTest(name):
                response = self.book(seats)
                self.assertEqual(response.status_code, 400)
                self.assertEqual(list(response.json()), ["seats"])
        self.assertNothingSaved()

    def test_malformed_requests_return_400(self):
        seat = self.seats[0].id
        for data in (
            {}, [], {"screening": self.screening.id}, {"seats": [seat]},
            {"screening": 999999, "seats": [seat]}, {"screening": "x", "seats": [seat]},
            {"screening": self.screening.id, "seats": "x"}, {"screening": self.screening.id, "seats": [None]},
            {"screening": self.screening.id, "seats": [10**30]}, {"screening": 10**30, "seats": [seat]},
        ):
            with self.subTest(data=data):
                response = self.client.post(reverse("booking-list"), data, content_type="application/json")
                self.assertEqual(response.status_code, 400)
        self.assertNothingSaved()

    def test_started_screening_is_rejected(self):
        just_started = Screening.objects.create(
            movie=self.movie, hall=self.other_hall, starts_at=timezone.now() - timedelta(minutes=1),
            ends_at=timezone.now() + timedelta(hours=2), base_price=Decimal("9.50"),
        )
        response = self.book([self.other_hall_seat], just_started)
        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.json(), {"screening": ["See seanss on juba alanud, kohti broneerida ei saa."]})
        self.assertNothingSaved()

    def test_visitor_cannot_book_or_read(self):
        self.client.logout()
        self.assertEqual(self.book(self.seats[:1]).status_code, 403)
        self.assertEqual(self.client.get(reverse("booking-list")).status_code, 403)
        self.assertNothingSaved()

    def test_csrf_token_is_required(self):
        client = Client(enforce_csrf_checks=True)
        client.force_login(self.mari)
        self.assertEqual(self.book(self.seats[:1], client=client).status_code, 403)
        self.assertNothingSaved()


class DoubleBookingTests(BookingTestData):
    """SRS FR-6.3: kui üks valitud kohtadest on võetud, ei salvestata midagi."""

    def test_taken_seat_returns_409_and_saves_nothing(self):
        self.book(self.seats[0:2])
        self.client.force_login(self.jaan)
        response = self.book(self.seats[1:3])
        self.assertEqual(response.status_code, 409)
        self.assertEqual(response.json(), {"detail": SEAT_TAKEN})
        self.assertFalse(Booking.objects.filter(user=self.jaan).exists())
        self.assertEqual(BookedSeat.objects.count(), 2)

    def test_same_seat_on_another_screening_is_free(self):
        self.book(self.seats[:1])
        self.assertEqual(self.book(self.seats[:1], self.later_screening).status_code, 201)

    def test_booked_seats_become_taken_on_the_seat_map(self):
        self.book(self.seats[:2])
        rows = self.client.get(reverse("screening-seats", args=[self.screening.id])).json()["rows"]
        self.assertEqual([s["number"] for s in rows[0]["seats"] if s["taken"]], [1, 2])


class MyBookingsTests(BookingTestData):
    """SRS FR-6.5: kasutaja näeb ainult enda broneeringuid, uusimad ees."""

    def get_list(self):
        return self.client.get(reverse("booking-list"))

    def test_lists_only_own_bookings_newest_first(self):
        first = self.book(self.seats[:1]).json()["id"]
        second = self.book(self.seats[1:3], self.later_screening).json()["id"]
        self.client.force_login(self.jaan)
        self.book(self.seats[3:4])

        self.client.force_login(self.mari)
        data = self.get_list().json()
        self.assertEqual([b["id"] for b in data], [second, first])
        self.assertEqual(data[0]["screening"]["movie"]["title"], "Aurora")
        self.assertEqual([s["number"] for s in data[0]["seats"]], [2, 3])

    def test_query_count_does_not_depend_on_number_of_bookings(self):
        for seat in self.seats[:5]:
            self.book([seat])
        # sessioon + kasutaja + kas on aegunuid + broneeringud + kohad
        with self.assertNumQueries(5):
            self.get_list()

    def test_other_users_booking_returns_404(self):
        url = reverse("booking-detail", args=[self.book(self.seats[:1]).json()["id"]])
        self.assertEqual(self.client.get(url).status_code, 200)
        self.client.force_login(self.jaan)
        self.assertEqual(self.client.get(url).status_code, 404)

    def test_bookings_are_not_in_the_public_api_index(self):
        self.assertNotIn("bookings", self.client.get("/api/").json())

    def test_bookings_are_never_cached(self):
        self.assertIn("no-store", self.get_list()["Cache-Control"])


class SimultaneousBookingTests(TransactionTestCase):
    """NFR-R3: kaks klienti korraga, kumbki oma andmebaasiühendusega."""

    def setUp(self):
        cinema = Cinema.objects.create(name="Kino", street_address="Tänav 1", city="Tallinn", postal_code="10111", country="Eesti")
        hall = Hall.objects.create(cinema=cinema, name="Saal 1", capacity=3)
        starts_at = timezone.now() + timedelta(days=1)
        self.screening = Screening.objects.create(
            movie=Movie.objects.create(title="Film"), hall=hall, starts_at=starts_at,
            ends_at=starts_at + timedelta(hours=2), base_price=Decimal("8.50"),
        )
        self.seats = [Seat.objects.create(hall=hall, row="A", number=number).id for number in (1, 2, 3)]
        self.users = [create_user("mari"), create_user("jaan")]

    def test_exactly_one_of_two_simultaneous_bookings_succeeds(self):
        barrier = Barrier(2)

        def book(user, seat_ids):
            try:
                client = Client()
                client.force_login(user)
                barrier.wait(timeout=10)
                data = {"screening": self.screening.id, "seats": seat_ids}
                return client.post(reverse("booking-list"), data, content_type="application/json").status_code
            finally:
                connection.close()

        # Ühine koht on keskmine ja kohad on saadetud vastupidises järjekorras
        first, second, third = self.seats
        for _ in range(10):
            with ThreadPoolExecutor(2) as pool:
                statuses = list(pool.map(book, self.users, [[first, second], [third, second]]))
            self.assertEqual(sorted(statuses), [201, 409])
            self.assertEqual((Booking.objects.count(), BookedSeat.objects.count()), (1, 2))
            Booking.objects.all().delete()
            barrier.reset()
