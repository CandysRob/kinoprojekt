from io import StringIO

from django.core.management import call_command
from django.test import TestCase

from .models import BookedSeat, Booking, News, Payment, Review, Screening, User


class SeedDemoDataTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed_demo_data", stdout=StringIO())

    def counts(self):
        return {model.__name__: model.objects.count() for model in (User, Screening, Booking, BookedSeat, Payment, Review, News)}

    def test_big_tables_have_at_least_100_rows(self):
        counts = self.counts()
        for name in ("Screening", "Booking", "BookedSeat", "Payment", "Review"):
            self.assertGreaterEqual(counts[name], 100, name)
        self.assertGreater(counts["User"], 0)
        self.assertGreater(counts["News"], 0)

    def test_second_run_adds_nothing(self):
        before = self.counts()
        call_command("seed_demo_data", stdout=StringIO())
        self.assertEqual(self.counts(), before)

    def test_booked_seats_match_booking_screening_and_hall(self):
        for booked in BookedSeat.objects.select_related("booking", "screening", "seat"):
            self.assertEqual(booked.screening_id, booked.booking.screening_id)
            self.assertEqual(booked.seat.hall_id, booked.screening.hall_id)

    def test_booking_total_and_payment_match_seats(self):
        for booking in Booking.objects.prefetch_related("seats", "payments"):
            seats = list(booking.seats.all())
            self.assertTrue(seats, booking)
            self.assertEqual(booking.total, sum(seat.price for seat in seats))
            payment = booking.payments.get()
            self.assertEqual(payment.amount, booking.total)
            self.assertEqual(payment.paid_at is None, booking.status == "ootel")

    def test_one_review_per_user_and_movie(self):
        pairs = list(Review.objects.values_list("user_id", "movie_id"))
        self.assertEqual(len(pairs), len(set(pairs)))
        self.assertFalse(Review.objects.exclude(rating__range=(1, 5)).exists())
