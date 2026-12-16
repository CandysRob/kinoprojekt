"""
Broneerimise API (SRS FR-6.1 – 6.5). Ainult sisselogitud kasutajale.

    POST /api/bookings/    {"screening": 5, "seats": [12, 13]} -> 201, uus broneering
    GET  /api/bookings/    kasutaja enda broneeringud, uusimad ees
    GET  /api/bookings/7/  üks enda broneering (võõras broneering annab 404)

Vead: 400 vigane päring või alanud seanss, 403 sisse logimata või CSRF-märgita,
409 koht on juba broneeritud.

Need andmed on igal kasutajal erinevad, seega vahemällu neid ei panda.
"""

from django.db import IntegrityError, transaction
from django.db.models import Prefetch
from django.utils.decorators import method_decorator
from django.views.decorators.cache import never_cache
from rest_framework import mixins, status, viewsets
from rest_framework.exceptions import APIException
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from .models import BookedSeat, Booking
from .serializers import BookingCreateSerializer, BookingSerializer

SEAT_CONSTRAINT = "unique_booked_seat_per_screening"


class SeatTaken(APIException):
    status_code = status.HTTP_409_CONFLICT
    default_detail = "See koht on sellel seansil juba broneeritud."
    default_code = "seat_taken"


def create_booking(user, screening, seats):
    """
    Salvestab broneeringu ja selle kohad ühes tehingus: kas kõik või mitte midagi.

    Me ei küsi enne, kas kohad on vabad, sest kahe päringu vahel võib keegi teine
    koha ära võtta. Otsustab andmebaasi piirang: kahest samaaegsest broneeringust
    õnnestub üks ja teine saab IntegrityErrori.
    """
    try:
        with transaction.atomic():
            booking = Booking.objects.create(user=user, screening=screening, total=screening.base_price * len(seats))
            BookedSeat.objects.bulk_create(
                [BookedSeat(booking=booking, screening=screening, seat=seat, price=screening.base_price) for seat in seats]
            )
    except IntegrityError as error:
        # Muu andmebaasi viga (nt kustutatud seanss) ei tähenda, et koht on võetud
        if error.__cause__.diag.constraint_name != SEAT_CONSTRAINT:
            raise
        raise SeatTaken() from error
    return booking


@method_decorator(never_cache, name="dispatch")
class BookingViewSet(mixins.ListModelMixin, mixins.RetrieveModelMixin, viewsets.GenericViewSet):
    permission_classes = [IsAuthenticated]
    serializer_class = BookingSerializer

    def get_queryset(self):
        # Ainult enda broneeringud, seega võõra broneeringu id annab 404.
        # Kaks päringut: broneeringud koos seansiga (JOIN) ja kõigi nende kohad.
        seats = BookedSeat.objects.select_related("seat").order_by("seat__row", "seat__number")
        return (
            Booking.objects.filter(user=self.request.user)
            .select_related("screening__movie", "screening__hall__cinema")
            .prefetch_related(Prefetch("seats", queryset=seats))
            .order_by("-created_at", "-id")
        )

    def create(self, request):
        serializer = BookingCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        booking = create_booking(request.user, **serializer.validated_data)
        data = self.get_serializer(self.get_queryset().get(pk=booking.pk)).data
        return Response(data, status=status.HTTP_201_CREATED)
