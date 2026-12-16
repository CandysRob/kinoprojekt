"""
API vaated. Iga vaade loeb andmed PostgreSQL-ist Django ORM-iga ja tagastab
need JSON-ina. ReadOnlyModelViewSet annab kaks aadressi:

    /api/movies/       -> list (kõik filmid)
    /api/movies/5/     -> retrieve (üks film, puudumisel 404)

Filmide ja seansside nimekirja saab filtreerida kuupäeva järgi:
/api/movies/?date=2026-11-28 ja /api/screenings/?date=2026-11-28
Filme saab filtreerida ka žanri ja kino järgi: /api/movies/?genre=3&cinema=2
Filmi otsing pealkirja järgi: /api/movies/?search=täht

Uudised: /api/news/ (avaldatud, uusimad ees), /api/news/?cinema=2
Arvustused: /api/reviews/?movie=5 (ühe filmi arvustused, uusimad ees),
POST /api/reviews/ lisab arvustuse (ainult sisselogitud kasutaja)
Istekohtade kaart: /api/screenings/5/seats/ (saali kohad ridade kaupa, broneeritud märgitud)

Nimekirjad (list) on vahemälus, vaata README "Vahemälu plaan" ja cinema/signals.py.
"""

from datetime import date, datetime, time, timedelta
from itertools import groupby

from django.core.cache import cache
from django.db.models import Avg, Q
from django.utils import timezone
from rest_framework import mixins, status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response

from .models import MAX_SEATS_PER_BOOKING, BookedSeat, Booking, Cinema, Genre, Movie, News, Review, Screening, Seat
from .serializers import (
    CinemaSerializer,
    GenreSerializer,
    MovieDetailSerializer,
    MovieListSerializer,
    NewsSerializer,
    ReviewCreateSerializer,
    ReviewSerializer,
    ScreeningSerializer,
)

MINUTE = 60
HOUR = 60 * MINUTE


class CachedListMixin:
    """Nimekiri tuleb vahemälust. Kui seal veel pole, tehakse päring ja vastus salvestatakse."""

    cache_seconds = MINUTE

    def get_cache_key(self):
        return f"api:{self.basename}:list"

    def list(self, request, *args, **kwargs):
        key = self.get_cache_key()
        if key is None:  # seda päringut vahemällu ei panda
            return super().list(request, *args, **kwargs)
        data = cache.get(key)
        if data is None:
            data = super().list(request, *args, **kwargs).data
            cache.set(key, data, self.cache_seconds)
        return Response(data)


def get_id_filter(request, name, message="Peab olema id (täisarv)."):
    """`?movie=5` -> "5". Puudumisel None, mitte-täisarvu korral 400."""
    value = request.query_params.get(name)
    # isascii(): ka "²" on Pythoni jaoks number (isdigit), aga int("²") annab vea
    if value and not (value.isascii() and value.isdigit()):
        raise ValidationError({name: message})
    return value


def get_search_filter(request):
    """`?search= täht ` -> "täht". Puudumisel või ainult tühikute korral "" (ei filtreeri)."""
    value = request.query_params.get("search", "").strip()
    if "\x00" in value:  # PostgreSQL ei luba tekstis nullmärki, ilma kontrollita tuleks 500
        raise ValidationError({"search": "Otsingus on lubamatu märk."})
    return value


def get_date_filter(request):
    """`?date=2026-11-28` -> date(2026, 11, 28). Ilma kuupäevata None, vigase kuupäeva korral 400."""
    value = request.query_params.get("date")
    if not value:
        return None
    try:
        return date.fromisoformat(value)
    except ValueError:
        raise ValidationError({"date": "Peab olema kuupäev kujul AAAA-KK-PP."})


def day_range(selected_date):
    """
    Päeva algus ja järgmise päeva algus Eesti aja järgi (settings.TIME_ZONE).

    Filtreerime vahemikuga `algus_aeg >= päeva algus AND algus_aeg < järgmise päeva algus`,
    mitte `starts_at__date`-iga. `__date` teeb SQL-is `(algus_aeg AT TIME ZONE ...)::date`
    ja sellise avaldise jaoks ei saa andmebaas indeksit `screening_starts_at_idx` kasutada,
    vaid peab läbi käima kõik seansid (pgbench-iga mõõdetuna umbes 10 korda aeglasem).
    Mõlemad piirid on kesköö Eesti aja järgi, seega on suveaja vahetuse päeval
    (23 või 25 tundi) vahemik samuti õige.
    """
    start = timezone.make_aware(datetime.combine(selected_date, time.min))
    end = timezone.make_aware(datetime.combine(selected_date + timedelta(days=1), time.min))
    return start, end


class MovieViewSet(CachedListMixin, viewsets.ReadOnlyModelViewSet):
    """
    Filmid pealkirja järgi. `?date=2026-11-28` näitab ainult filme, millel on sel päeval seanss,
    `?genre=3` ainult selle žanri filme, `?cinema=2` filme, millel on selles kinos tulevane seanss.
    `?search=täht` otsib pealkirja osa järgi, suur- ja väiketähed on samad
    ning täpitähti pole vaja ("pohjataht" leiab "Põhjatäht"). Filtreid saab kasutada koos.
    """

    cache_seconds = 10 * MINUTE

    def get_cache_key(self):
        # Otsingutekste on lõputult palju ja sama teksti küsitakse harva uuesti, seega neid ei salvesta
        if get_search_filter(self.request):
            return None
        # Igal kuupäeva, žanri ja kino kombinatsioonil on oma kirje, ilma filtrita nimekirjal oma
        selected_date = get_date_filter(self.request) or "all"
        genre = get_id_filter(self.request, "genre") or "all"
        cinema = get_id_filter(self.request, "cinema") or "all"
        return f"api:movie:list:{selected_date}:{genre}:{cinema}"

    def get_queryset(self):
        # prefetch_related laeb kõigi filmide žanrid ühe lisapäringuga, mitte iga filmi jaoks eraldi
        queryset = Movie.objects.prefetch_related("genres").order_by("title")
        if self.action != "list":
            # Filmi lehel on ka keskmine hinne (ilma hindeta arvustusi AVG ei arvesta)
            return queryset.annotate(average_rating=Avg("reviews__rating"))

        genre = get_id_filter(self.request, "genre")
        if genre:
            queryset = queryset.filter(genres=genre)
        search = get_search_filter(self.request)
        if search:
            # SQL: pealkiri LIKE '%...%' suurtähtedes. Django muudab kasutaja "%" ja "_" tavalisteks märkideks.
            # unaccent võtab täpid ära nii pealkirjast kui otsingust: õ, ö -> o, ä -> a, ü -> u, š -> s, ž -> z.
            queryset = queryset.filter(title__unaccent__icontains=search)

        # Seansi tingimused kogume kokku ja anname ühele filter()-ile, et need kehtiksid
        # SAMA seansi kohta. Kaks eraldi filter()-it leiaks ka filmi, millel on sel päeval
        # seanss ühes kinos ja valitud kinos hoopis teisel päeval.
        screening = {}
        selected_date = get_date_filter(self.request)
        if selected_date:
            # Seanss algab sel päeval Eesti aja järgi (vt day_range)
            screening["screenings__starts_at__gte"], screening["screenings__starts_at__lt"] = day_range(selected_date)
        cinema = get_id_filter(self.request, "cinema")
        if cinema:
            screening["screenings__hall__cinema"] = cinema
            if not selected_date:
                screening["screenings__starts_at__gte"] = timezone.now()
        if screening:
            # distinct(): film tuleb nimekirja ühe korra, ka siis, kui sobivaid seansse on mitu
            queryset = queryset.filter(**screening).distinct()
        return queryset

    def get_serializer_class(self):
        # Nimekirjas pole kirjeldust vaja, filmi lehel on
        return MovieDetailSerializer if self.action == "retrieve" else MovieListSerializer


class GenreViewSet(CachedListMixin, viewsets.ReadOnlyModelViewSet):
    queryset = Genre.objects.order_by("name")
    serializer_class = GenreSerializer
    cache_seconds = HOUR


class CinemaViewSet(CachedListMixin, viewsets.ReadOnlyModelViewSet):
    queryset = Cinema.objects.prefetch_related("halls").order_by("name")
    serializer_class = CinemaSerializer
    cache_seconds = HOUR


class ScreeningViewSet(CachedListMixin, viewsets.ReadOnlyModelViewSet):
    """
    Seansid algusaja järgi. Nimekirjas ainult tulevased.
    `?movie=5` näitab ühe filmi seansse, `?date=2026-11-28` ühe päeva seansse.
    """

    serializer_class = ScreeningSerializer
    # Lühike aeg, sest nimekirjas on ainult tulevased seansid
    cache_seconds = MINUTE

    def get_movie_filter(self):
        return get_id_filter(self.request, "movie", "Peab olema filmi id (täisarv).")

    def get_cache_key(self):
        # Igal filmi ja kuupäeva kombinatsioonil on oma kirje, ilma filtrita nimekirjal oma
        movie = self.get_movie_filter() or "all"
        selected_date = get_date_filter(self.request) or "all"
        return f"api:screening:list:{movie}:{selected_date}"

    def get_queryset(self):
        # select_related toob filmi, saali ja kino samas päringus (SQL JOIN)
        queryset = Screening.objects.select_related("movie", "hall__cinema").order_by("starts_at")
        if self.action != "list":
            return queryset

        queryset = queryset.filter(starts_at__gte=timezone.now())
        movie = self.get_movie_filter()
        if movie:
            queryset = queryset.filter(movie_id=movie)
        selected_date = get_date_filter(self.request)
        if selected_date:
            # Seanss algab sel päeval Eesti aja järgi (vt day_range)
            start, end = day_range(selected_date)
            queryset = queryset.filter(starts_at__gte=start, starts_at__lt=end)
        return queryset

    @action(detail=True)
    def seats(self, request, pk=None):
        """
        Istekohtade kaart (SRS FR-4.1, FR-4.2): /api/screenings/5/seats/

        Seansi saali kõik kohad ridade kaupa, rea sees numbri järgi. Juba
        broneeritud kohtadel on "taken": true. Vahemälus see ei ole, sest
        broneeritud kohad muutuvad iga broneeringuga.

        Kaks päringut (lisaks seansile):
        - saali kohad: WHERE kinosaal_id = ... ORDER BY rida, istekoht kasutab
          indeksit unique_seat_in_hall (kinosaal_id, rida, istekoht)
        - broneeritud kohad: WHERE seansi_id = ... kasutab indeksit
          unique_booked_seat_per_screening (seansi_id, istekoha_id)
        """
        screening = self.get_object()
        # Aegunud broneeringu kohad on vabad, kuigi read kustutab alles järgmine broneerija (booking_views.py)
        expired = Booking.objects.expired().filter(screening=screening)
        booked = BookedSeat.objects.filter(screening=screening).exclude(booking__in=expired)
        taken = set(booked.values_list("seat_id", flat=True))
        seats = Seat.objects.filter(hall_id=screening.hall_id).order_by("row", "number")
        rows = [
            {
                "row": row,
                "seats": [{"id": seat.id, "number": seat.number, "taken": seat.id in taken} for seat in row_seats],
            }
            for row, row_seats in groupby(seats, key=lambda seat: seat.row)
        ]
        return Response({"max_seats": MAX_SEATS_PER_BOOKING, "rows": rows})


class NewsViewSet(CachedListMixin, viewsets.ReadOnlyModelViewSet):
    """
    Avaldatud uudised, uusimad ees. Mustandeid (published_at = null) ja
    tulevikku ajastatud uudiseid ei näidata.
    `?cinema=2` näitab selle kino uudiseid ja uudiseid, mis on kõigile kinodele.
    """

    serializer_class = NewsSerializer
    cache_seconds = 5 * MINUTE
    latest_count = 20

    def get_cache_key(self):
        return f"api:news:list:{get_id_filter(self.request, 'cinema') or 'all'}"

    def get_queryset(self):
        # order_by("-published_at") + LIMIT kasutab indeksit news_published_at_idx
        queryset = News.objects.select_related("cinema").filter(published_at__lte=timezone.now()).order_by("-published_at")
        if self.action != "list":
            return queryset
        cinema = get_id_filter(self.request, "cinema")
        if cinema:
            queryset = queryset.filter(Q(cinema_id=cinema) | Q(cinema__isnull=True))
        return queryset[: self.latest_count]


class ReviewViewSet(CachedListMixin, mixins.ListModelMixin, viewsets.GenericViewSet):
    """
    Ühe filmi arvustused, uusimad ees: /api/reviews/?movie=5 (movie on kohustuslik).

    POST /api/reviews/ {"movie": 5, "rating": 4, "comment": "..."} lisab sisselogitud kasutaja
    arvustuse. Külastaja saab vastuse 403 (settings.py: IsAuthenticatedOrReadOnly).
    """

    serializer_class = ReviewSerializer
    cache_seconds = 10 * MINUTE
    latest_count = 50

    def get_movie(self):
        movie = get_id_filter(self.request, "movie")
        if not movie:
            raise ValidationError({"movie": "Filmi id on kohustuslik, nt ?movie=5."})
        return movie

    def get_cache_key(self):
        # Sama võti kustutatakse signals.py-s, kui selle filmi arvustus muutub
        return review_cache_key(self.get_movie())

    def get_queryset(self):
        # WHERE filmi_id = 5 ORDER BY loodud DESC kasutab indeksit review_movie_created_idx
        return Review.objects.select_related("user").filter(movie_id=self.get_movie()).order_by("-created_at")[: self.latest_count]

    def create(self, request):
        serializer = ReviewCreateSerializer(data=request.data, context={"request": request})
        serializer.is_valid(raise_exception=True)
        review = serializer.save(user=request.user)  # signals.py kustutab selle filmi arvustused vahemälust
        review.refresh_from_db()  # loomise aja paneb andmebaas
        return Response(ReviewSerializer(review).data, status=status.HTTP_201_CREATED)


def review_cache_key(movie_id):
    return f"api:review:list:{movie_id}"
