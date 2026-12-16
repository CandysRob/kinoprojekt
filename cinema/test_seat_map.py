from decimal import Decimal

from django.urls import reverse

from .models import BookedSeat, Booking, Hall, Screening, Seat, User
from .test_api import ApiTestData


class SeatMapApiTests(ApiTestData):
    """SRS FR-4.1 (kõik kohad ridade kaupa) ja FR-4.2 (broneeritud kohad on võetud)."""

    @classmethod
    def setUpTestData(cls):
        super().setUpTestData()
        # Lisatakse segamini, et kontrollida järjestust: read A, B, numbrid kasvavalt
        for row, number in [("B", 2), ("A", 3), ("B", 1), ("A", 1), ("A", 2)]:
            Seat.objects.create(hall=cls.hall, row=row, number=number)
        cls.a2 = Seat.objects.get(hall=cls.hall, row="A", number=2)
        cls.b1 = Seat.objects.get(hall=cls.hall, row="B", number=1)

        # Teise saali koht ei tohi kaardile sattuda
        other_hall = Hall.objects.create(cinema=cls.cinema, name="Saal 2", capacity=1)
        Seat.objects.create(hall=other_hall, row="A", number=1)

        user = User.objects.create_user("mari", "mari@example.com", "parool123", first_name="Mari", last_name="Tamm", phone_number="+372 5555 5555")
        booking = Booking.objects.create(user=user, screening=cls.screening, total=Decimal("19.00"))
        for seat in (cls.a2, cls.b1):
            BookedSeat.objects.create(booking=booking, screening=cls.screening, seat=seat, price=Decimal("9.50"))

        # Sama koht teisel seansil on broneeritud, aga see ei puuduta cls.screening-it
        other_booking = Booking.objects.create(user=user, screening=cls.later_screening, total=Decimal("9.50"))
        cls.a1 = Seat.objects.get(hall=cls.hall, row="A", number=1)
        BookedSeat.objects.create(booking=other_booking, screening=cls.later_screening, seat=cls.a1, price=Decimal("9.50"))

    def get_map(self, screening):
        return self.client.get(reverse("screening-seats", args=[screening.id]))

    def test_rows_are_grouped_and_seats_ordered_by_number(self):
        rows = self.get_map(self.screening).json()["rows"]
        self.assertEqual([r["row"] for r in rows], ["A", "B"])
        self.assertEqual([s["number"] for s in rows[0]["seats"]], [1, 2, 3])
        self.assertEqual([s["number"] for s in rows[1]["seats"]], [1, 2])

    def test_booked_seats_are_taken_only_on_their_screening(self):
        rows = self.get_map(self.screening).json()["rows"]
        taken = {f'{r["row"]}{s["number"]}' for r in rows for s in r["seats"] if s["taken"]}
        self.assertEqual(taken, {"A2", "B1"})

        rows = self.get_map(self.later_screening).json()["rows"]
        taken = {f'{r["row"]}{s["number"]}' for r in rows for s in r["seats"] if s["taken"]}
        self.assertEqual(taken, {"A1"})

    def test_max_seats_is_ten(self):
        self.assertEqual(self.get_map(self.screening).json()["max_seats"], 10)

    def test_hall_without_seats_returns_empty_rows(self):
        empty_hall = Hall.objects.create(cinema=self.cinema, name="Saal 3", capacity=0)
        screening = Screening.objects.create(
            movie=self.movie, hall=empty_hall, starts_at=self.screening.starts_at,
            ends_at=self.screening.ends_at, base_price=Decimal("9.50"),
        )
        self.assertEqual(self.get_map(screening).json()["rows"], [])

    def test_missing_screening_returns_404(self):
        self.assertEqual(self.client.get(reverse("screening-seats", args=[999999])).status_code, 404)

    def test_uses_three_queries_whatever_the_hall_size(self):
        # seanss + broneeritud kohad + saali kohad
        with self.assertNumQueries(3):
            self.get_map(self.screening)

    def test_screening_detail_works_for_seat_page(self):
        # Kaardi leht laeb ka seansi andmed (film, kino, saal, hind)
        data = self.client.get(reverse("screening-detail", args=[self.screening.id])).json()
        self.assertEqual(data["base_price"], "9.50")
        self.assertEqual(data["hall"]["name"], "Saal 1")

    def test_map_is_not_cached(self):
        self.get_map(self.screening)
        BookedSeat.objects.filter(seat=self.b1, screening=self.screening).delete()
        rows = self.get_map(self.screening).json()["rows"]
        self.assertFalse(rows[1]["seats"][0]["taken"])

    def test_past_screening_map_still_loads(self):
        # Alanud seansi kaarti saab vaadata; valimise keelab leht, broneerimise hiljem API (FR-6.4)
        self.assertEqual(self.get_map(self.past_screening).status_code, 200)
