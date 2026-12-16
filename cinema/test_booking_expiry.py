from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta
from decimal import Decimal
from threading import Barrier

from django.db import connection
from django.test import Client, TransactionTestCase
from django.urls import reverse
from django.utils import timezone

from .models import BookedSeat, Booking, Cinema, Hall, Movie, Payment, Screening, Seat, User
from .test_bookings import BookingTestData, create_user
from .test_payments import pay


class ExpiryTestData(BookingTestData):
    def setUp(self):
        super().setUp()
        self.booking = Booking.objects.get(pk=self.book(self.seats[:2]).json()["id"])

    def make_older(self, minutes):
        Booking.objects.filter(pk=self.booking.pk).update(created_at=timezone.now() - timedelta(minutes=minutes))

    def taken_seats(self):
        rows = self.client.get(reverse("screening-seats", args=[self.screening.id])).json()["rows"]
        return [seat["number"] for row in rows for seat in row["seats"] if seat["taken"]]

    def cancel(self, booking=None):
        return self.client.post(reverse("booking-cancel", args=[(booking or self.booking).id]))

    def assertCancelled(self):
        self.booking.refresh_from_db()
        self.assertEqual(self.booking.status, "tühistatud")
        self.assertEqual(self.booking.seats.count(), 0)


class BookingExpiryTests(ExpiryTestData):
    """Maksmata broneering aegub 15 minutiga (SRS Q6)."""

    def test_seats_are_held_until_15_minutes(self):
        self.make_older(minutes=14)
        self.assertEqual(self.taken_seats(), [1, 2])
        self.client.force_login(self.jaan)
        self.assertEqual(self.book(self.seats[:1]).status_code, 409)

    def test_seats_are_free_for_others_after_15_minutes(self):
        self.make_older(minutes=15)
        self.client.force_login(self.jaan)
        self.assertEqual(self.taken_seats(), [])
        self.assertEqual(self.book(self.seats[:1]).status_code, 201)
        self.assertEqual(self.taken_seats(), [1])
        self.assertCancelled()

    def test_owner_sees_expired_booking_as_cancelled(self):
        self.make_older(minutes=15)
        data = self.client.get(reverse("booking-list")).json()[0]
        self.assertEqual((data["status"], data["seats"], data["expires_at"], data["total"]), ("tühistatud", [], None, "19.00"))

    def test_expired_booking_cannot_be_paid(self):
        self.make_older(minutes=15)
        response = pay(self.client, self.booking)
        self.assertEqual(response.status_code, 409)
        self.assertIn("tühistatud", response.json()["detail"])
        self.assertEqual(Payment.objects.count(), 0)
        self.assertCancelled()

    def test_failed_payment_does_not_extend_the_time(self):
        self.make_older(minutes=14)
        pay(self.client, self.booking, test_result="ebaõnnestunud")
        self.make_older(minutes=15)
        self.assertEqual(self.taken_seats(), [])

    def test_paid_booking_never_expires(self):
        pay(self.client, self.booking)
        self.make_older(minutes=60 * 24)
        self.assertEqual(self.client.get(reverse("booking-list")).json()[0]["status"], "makstud")
        self.assertEqual(self.taken_seats(), [1, 2])

    def test_response_tells_when_the_booking_expires(self):
        data = self.client.get(reverse("booking-detail", args=[self.booking.id])).json()
        held = datetime.fromisoformat(data["expires_at"]) - datetime.fromisoformat(data["created_at"])
        self.assertEqual(held, timedelta(minutes=15))


class CancelBookingTests(ExpiryTestData):
    def test_owner_can_cancel_unpaid_booking(self):
        response = self.cancel()
        self.assertEqual(response.status_code, 200, response.content)
        self.assertEqual((response.json()["status"], response.json()["seats"]), ("tühistatud", []))
        self.assertCancelled()
        self.assertEqual(self.taken_seats(), [])

    def test_paid_or_already_cancelled_booking_cannot_be_cancelled(self):
        self.cancel()
        self.assertEqual(self.cancel().status_code, 409)

        paid = Booking.objects.get(pk=self.book(self.seats[5:6]).json()["id"])
        pay(self.client, paid)
        self.assertEqual(self.cancel(paid).status_code, 409)
        self.assertEqual(self.taken_seats(), [6])

    def test_only_the_owner_can_cancel(self):
        self.client.force_login(self.jaan)
        self.assertEqual(self.cancel().status_code, 404)
        self.client.logout()
        self.assertEqual(self.cancel().status_code, 403)
        self.assertEqual(self.taken_seats(), [1, 2])

    def test_cancelling_in_admin_frees_the_seats(self):
        admin = User.objects.create_superuser("boss", "boss@example.com", "parool123", first_name="B", last_name="B", phone_number="5")
        self.client.force_login(admin)
        created = timezone.localtime(self.booking.created_at)
        data = {
            "user": self.mari.pk, "screening": self.screening.pk, "status": "tühistatud", "total": "19.00",
            "created_at_0": created.strftime("%Y-%m-%d"), "created_at_1": created.strftime("%H:%M:%S"),
            "seats-TOTAL_FORMS": 2, "seats-INITIAL_FORMS": 2, "seats-MIN_NUM_FORMS": 0, "seats-MAX_NUM_FORMS": 1000,
        }
        for i, seat in enumerate(self.booking.seats.order_by("id")):
            data |= {
                f"seats-{i}-id": seat.pk, f"seats-{i}-booking": self.booking.pk, f"seats-{i}-price": seat.price,
                f"seats-{i}-screening": seat.screening_id, f"seats-{i}-seat": seat.seat_id,
            }
        response = self.client.post(reverse("admin:cinema_booking_change", args=[self.booking.pk]), data)
        self.assertEqual(response.status_code, 302)
        self.assertCancelled()


class SimultaneousPayAndCancelTests(TransactionTestCase):
    def test_booking_is_either_paid_or_cancelled_never_both(self):
        cinema = Cinema.objects.create(name="Kino", street_address="Tänav 1", city="Tallinn", postal_code="10111", country="Eesti")
        hall = Hall.objects.create(cinema=cinema, name="Saal 1", capacity=1)
        seat = Seat.objects.create(hall=hall, row="A", number=1)
        starts_at = timezone.now() + timedelta(days=1)
        screening = Screening.objects.create(
            movie=Movie.objects.create(title="Film"), hall=hall, starts_at=starts_at,
            ends_at=starts_at + timedelta(hours=2), base_price=Decimal("8.50"),
        )
        user = create_user("mari")

        for _ in range(10):
            booking = Booking.objects.create(user=user, screening=screening, total=Decimal("8.50"))
            BookedSeat.objects.create(booking=booking, screening=screening, seat=seat, price=Decimal("8.50"))
            barrier = Barrier(2)

            def run(action):
                try:
                    client = Client()
                    client.force_login(user)
                    barrier.wait(timeout=10)
                    if action == "pay":
                        return pay(client, booking).status_code
                    return client.post(reverse("booking-cancel", args=[booking.id])).status_code
                finally:
                    connection.close()

            with ThreadPoolExecutor(2) as pool:
                paid, cancelled = pool.map(run, ["pay", "cancel"])
            booking.refresh_from_db()
            if booking.status == "makstud":
                self.assertEqual((paid, cancelled), (201, 409))
                self.assertEqual((booking.seats.count(), booking.payments.count()), (1, 1))
            else:
                self.assertEqual(booking.status, "tühistatud")
                self.assertEqual((paid, cancelled), (409, 200))
                self.assertEqual((booking.seats.count(), booking.payments.count()), (0, 0))
            booking.delete()
