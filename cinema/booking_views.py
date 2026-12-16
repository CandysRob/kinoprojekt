"""
Broneerimise ja maksmise API (SRS FR-6.1 – 6.5, FR-7.1 – 7.3). Ainult sisselogitud kasutajale.

    POST /api/bookings/    {"screening": 5, "seats": [12, 13]} -> 201, uus broneering
    GET  /api/bookings/    kasutaja enda broneeringud, uusimad ees
    GET  /api/bookings/7/  üks enda broneering (võõras broneering annab 404)
    POST /api/bookings/7/payments/  {"method": "kaart"} -> 201, makse ja broneering
    POST /api/bookings/7/cancel/    tühistab maksmata broneeringu ja vabastab kohad

Vead: 400 vigane päring või alanud seanss, 403 sisse logimata või CSRF-märgita,
409 koht on juba broneeritud või broneering ei ole enam ootel.

Ka ebaõnnestunud makse annab 201, sest makse rida salvestati. Tulemus on
vastuses väljal payment.status.

Maksmata broneering aegub 15 minutiga (models.py: BOOKING_HOLD). Eraldi taustatööd
selleks ei ole: aegunud broneeringud tühistatakse siis, kui keegi broneerib samale
seansile või kui omanik oma broneeringuid vaatab või maksab.

Need andmed on igal kasutajal erinevad, seega vahemällu neid ei panda.
"""

from django.db import IntegrityError, transaction
from django.db.models import Prefetch
from django.shortcuts import get_object_or_404
from django.utils import timezone
from django.utils.decorators import method_decorator
from django.views.decorators.cache import never_cache
from rest_framework import mixins, status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import APIException, ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from . import payment_provider
from .models import BookedSeat, Booking, BookingStatus, Payment, PaymentStatus
from .serializers import BookingCreateSerializer, BookingSerializer, PaymentCreateSerializer, PaymentSerializer

SEAT_CONSTRAINT = "unique_booked_seat_per_screening"


class SeatTaken(APIException):
    status_code = status.HTTP_409_CONFLICT
    default_detail = "See koht on sellel seansil juba broneeritud."
    default_code = "seat_taken"


class BookingNotPending(APIException):
    status_code = status.HTTP_409_CONFLICT
    default_detail = "Maksta saab ainult ootel broneeringut."
    default_code = "booking_not_pending"


def cancel_expired(bookings):
    """Tühistab antud broneeringutest need, mille maksmise aeg on läbi."""
    expired = bookings.expired()
    if expired.exists():  # tavaliselt pole ühtegi, siis piisab ühest päringust
        expired.cancel()


def create_booking(user, screening, seats):
    """
    Salvestab broneeringu ja selle kohad ühes tehingus: kas kõik või mitte midagi.

    Me ei küsi enne, kas kohad on vabad, sest kahe päringu vahel võib keegi teine
    koha ära võtta. Otsustab andmebaasi piirang: kahest samaaegsest broneeringust
    õnnestub üks ja teine saab IntegrityErrori.
    """
    cancel_expired(Booking.objects.filter(screening=screening))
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


@transaction.atomic
def pay_booking(user, booking_id, method, test_result):
    """
    Maksab ootel broneeringu ja salvestab makse ka siis, kui see ebaõnnestus.

    select_for_update lukustab broneeringu rea: kui sama broneeringut makstakse kaks
    korda korraga, ootab teine päring esimese järel ja näeb juba olekut "makstud".
    """
    booking = get_object_or_404(
        Booking.objects.select_for_update(of=("self",)).select_related("screening"), user=user, pk=booking_id
    )
    if booking.status == BookingStatus.CANCELLED or (booking.expires_at and booking.expires_at <= timezone.now()):
        raise BookingNotPending("Broneering on tühistatud ja kohad vabastatud. Vali kohad uuesti.")
    if booking.status != BookingStatus.PENDING:
        raise BookingNotPending()
    if booking.screening.starts_at <= timezone.now():
        raise ValidationError({"booking": ["See seanss on juba alanud, broneeringut maksta ei saa."]})

    result = payment_provider.charge(booking.total, method, test_result)
    succeeded = result.status == PaymentStatus.SUCCEEDED
    payment = Payment.objects.create(
        booking=booking,
        amount=booking.total,
        method=method,
        status=result.status,
        reference=result.reference,
        paid_at=timezone.now() if succeeded else None,
    )
    if succeeded:
        booking.status = BookingStatus.PAID
        booking.save(update_fields=["status"])
    return payment


@method_decorator(never_cache, name="dispatch")
class BookingViewSet(mixins.ListModelMixin, mixins.RetrieveModelMixin, viewsets.GenericViewSet):
    permission_classes = [IsAuthenticated]
    serializer_class = BookingSerializer

    def initial(self, request, *args, **kwargs):
        super().initial(request, *args, **kwargs)  # siin kontrollitakse, kas kasutaja on sisse logitud
        cancel_expired(Booking.objects.filter(user=request.user))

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

    @action(detail=True, methods=["post"])
    def payments(self, request, pk=None):
        serializer = PaymentCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        # get_object: võõras, puuduv või vigane id annab 404
        payment = pay_booking(request.user, self.get_object().pk, **serializer.validated_data)
        data = {"payment": PaymentSerializer(payment).data, "booking": self.get_serializer(self.get_object()).data}
        return Response(data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["post"])
    def cancel(self, request, pk=None):
        # Makstud broneeringut tühistada ei saa, sest raha tagastamise reegleid pole veel (SRS Q8)
        if not Booking.objects.filter(pk=self.get_object().pk).cancel():
            raise BookingNotPending("Tühistada saab ainult ootel broneeringut.")
        return Response(self.get_serializer(self.get_object()).data)
