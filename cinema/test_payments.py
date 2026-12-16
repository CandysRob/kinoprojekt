from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from decimal import Decimal
from threading import Barrier

from django.db import connection
from django.test import Client, TransactionTestCase
from django.urls import reverse
from django.utils import timezone

from .models import Booking, Cinema, Hall, Movie, Payment, Screening
from .test_bookings import BookingTestData, create_user


def pay(client, booking, **changes):
    url = reverse("booking-payments", args=[booking.id])
    return client.post(url, {"method": "kaart", **changes}, content_type="application/json")


class PaymentTests(BookingTestData):
    """SRS FR-7.1 – 7.3."""

    def setUp(self):
        super().setUp()
        self.booking = Booking.objects.get(pk=self.book(self.seats[:2]).json()["id"])

    def assertBookingStatus(self, status):
        self.booking.refresh_from_db()
        self.assertEqual(self.booking.status, status)

    def test_successful_payment_marks_booking_paid(self):
        response = pay(self.client, self.booking)
        self.assertEqual(response.status_code, 201, response.content)
        self.assertEqual(response.json()["payment"]["status"], "õnnestunud")
        self.assertEqual(response.json()["booking"]["status"], "makstud")

        self.assertBookingStatus("makstud")
        payment = self.booking.payments.get()
        self.assertEqual((payment.amount, payment.method, payment.status), (Decimal("19.00"), "kaart", "õnnestunud"))
        self.assertTrue(payment.reference.startswith("TEST-"))
        self.assertLess(timezone.now() - payment.paid_at, timedelta(minutes=1))

    def test_failed_and_cancelled_payments_are_stored_and_can_be_retried(self):
        for result in ("ebaõnnestunud", "tühistatud"):
            with self.subTest(result=result):
                response = pay(self.client, self.booking, test_result=result)
                self.assertEqual(response.status_code, 201, response.content)
                self.assertEqual(response.json()["booking"]["status"], "ootel")
                self.assertBookingStatus("ootel")
                payment = self.booking.payments.latest("id")
                self.assertEqual((payment.status, payment.amount, payment.paid_at), (result, Decimal("19.00"), None))
                self.assertTrue(payment.reference)

        self.assertEqual(pay(self.client, self.booking, method="pangalink").status_code, 201)
        self.assertBookingStatus("makstud")
        statuses = self.booking.payments.order_by("id").values_list("status", flat=True)
        self.assertEqual(list(statuses), ["ebaõnnestunud", "tühistatud", "õnnestunud"])

    def test_seats_stay_booked_after_failed_payment(self):
        pay(self.client, self.booking, test_result="ebaõnnestunud")
        self.assertEqual(self.book(self.seats[:1]).status_code, 409)

    def test_paid_booking_cannot_be_paid_again(self):
        pay(self.client, self.booking)
        response = pay(self.client, self.booking)
        self.assertEqual(response.status_code, 409)
        self.assertEqual(response.json(), {"detail": "Maksta saab ainult ootel broneeringut."})
        self.assertEqual(Payment.objects.count(), 1)

    def test_client_cannot_choose_the_amount(self):
        pay(self.client, self.booking, amount="0.01")
        self.assertEqual(Payment.objects.get().amount, Decimal("19.00"))

    def test_invalid_method_or_result_is_rejected(self):
        for changes in ({"method": ""}, {"method": "sularaha"}, {"test_result": "makstud"}):
            with self.subTest(changes=changes):
                self.assertEqual(pay(self.client, self.booking, **changes).status_code, 400)
        self.assertEqual(Payment.objects.count(), 0)

    def test_started_screening_cannot_be_paid(self):
        Screening.objects.filter(pk=self.screening.pk).update(starts_at=timezone.now() - timedelta(minutes=1))
        self.assertEqual(pay(self.client, self.booking).status_code, 400)
        self.assertEqual(Payment.objects.count(), 0)

    def test_only_the_owner_can_pay(self):
        self.client.force_login(self.jaan)
        self.assertEqual(pay(self.client, self.booking).status_code, 404)
        self.client.logout()
        self.assertEqual(pay(self.client, self.booking).status_code, 403)
        self.assertEqual(Payment.objects.count(), 0)

    def test_csrf_token_is_required(self):
        client = Client(enforce_csrf_checks=True)
        client.force_login(self.mari)
        self.assertEqual(pay(client, self.booking).status_code, 403)
        self.assertEqual(Payment.objects.count(), 0)


class SimultaneousPaymentTests(TransactionTestCase):
    def test_two_simultaneous_payments_charge_once(self):
        cinema = Cinema.objects.create(name="Kino", street_address="Tänav 1", city="Tallinn", postal_code="10111", country="Eesti")
        starts_at = timezone.now() + timedelta(days=1)
        screening = Screening.objects.create(
            movie=Movie.objects.create(title="Film"), hall=Hall.objects.create(cinema=cinema, name="Saal 1", capacity=1),
            starts_at=starts_at, ends_at=starts_at + timedelta(hours=2), base_price=Decimal("8.50"),
        )
        user = create_user("mari")

        for _ in range(10):
            booking = Booking.objects.create(user=user, screening=screening, total=Decimal("8.50"))
            barrier = Barrier(2)

            def pay_once(_):
                try:
                    client = Client()
                    client.force_login(user)
                    barrier.wait(timeout=10)
                    return pay(client, booking).status_code
                finally:
                    connection.close()

            with ThreadPoolExecutor(2) as pool:
                self.assertEqual(sorted(pool.map(pay_once, range(2))), [201, 409])
            self.assertEqual(booking.payments.count(), 1)
