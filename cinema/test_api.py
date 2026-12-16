from datetime import datetime, timedelta
from decimal import Decimal

from django.core.cache import cache
from django.db import connection
from django.test import TestCase
from django.test.utils import CaptureQueriesContext
from django.urls import reverse
from django.utils import timezone

from .models import Cinema, Genre, Hall, Movie, MovieGenre, Screening


class ApiTestData(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.drama = Genre.objects.create(name="Draama")
        cls.movie = Movie.objects.create(title="Põhjatäht", description="Film tähest.", duration_minutes=110)
        cls.other_movie = Movie.objects.create(title="Aurora", duration_minutes=95)
        MovieGenre.objects.create(movie=cls.movie, genre=cls.drama)

        cls.cinema = Cinema.objects.create(
            name="Kino Täht", street_address="Tänav 1", city="Tallinn", postal_code="10111", country="Eesti"
        )
        cls.hall = Hall.objects.create(cinema=cls.cinema, name="Saal 1", capacity=80)

        def screening(movie, starts_at):
            return Screening.objects.create(
                movie=movie, hall=cls.hall, starts_at=starts_at, ends_at=starts_at + timedelta(hours=2), base_price=Decimal("9.50")
            )

        now = timezone.now()
        cls.screening = screening(cls.movie, now + timedelta(days=1))
        cls.later_screening = screening(cls.other_movie, now + timedelta(days=2))
        cls.past_screening = screening(cls.movie, now - timedelta(days=1))


class MovieApiTests(ApiTestData):
    def test_list_returns_movies_with_genres(self):
        data = self.client.get(reverse("movie-list")).json()
        self.assertEqual([m["title"] for m in data], ["Aurora", "Põhjatäht"])
        self.assertEqual(data[1]["genres"], [{"id": self.drama.id, "name": "Draama"}])

    def test_detail_includes_description(self):
        data = self.client.get(reverse("movie-detail", args=[self.movie.id])).json()
        self.assertEqual(data["description"], "Film tähest.")

    def test_missing_movie_returns_404(self):
        self.assertEqual(self.client.get(reverse("movie-detail", args=[999999])).status_code, 404)


class MovieDateFilterTests(ApiTestData):
    @classmethod
    def setUpTestData(cls):
        super().setUpTestData()

        def screening(movie, year, month, day, hour, minute=0):
            # make_aware kasutab settings.TIME_ZONE-i ehk Eesti aega
            starts_at = timezone.make_aware(datetime(year, month, day, hour, minute))
            Screening.objects.create(
                movie=movie, hall=cls.hall, starts_at=starts_at, ends_at=starts_at + timedelta(hours=2), base_price=Decimal("9.50")
            )

        # Põhjatähel on 10. märtsil kaks seanssi
        screening(cls.movie, 2030, 3, 10, 14)
        screening(cls.movie, 2030, 3, 10, 20)
        # Aurora algab 11. märtsil 00:30 Eesti aja järgi (UTC järgi on see veel 10. märts)
        screening(cls.other_movie, 2030, 3, 11, 0, 30)

    def titles(self, date):
        return [m["title"] for m in self.client.get(reverse("movie-list"), {"date": date}).json()]

    def test_movie_with_many_screenings_on_date_appears_once(self):
        self.assertEqual(self.titles("2030-03-10"), ["Põhjatäht"])

    def test_date_is_in_estonian_time(self):
        self.assertEqual(self.titles("2030-03-11"), ["Aurora"])

    def test_date_without_screenings_returns_empty_list(self):
        self.assertEqual(self.titles("2030-03-12"), [])

    def test_without_date_returns_all_movies(self):
        self.titles("2030-03-12")  # filtreeritud nimekiri ei tohi jääda vahemälus ilma filtrita nimekirja asemele
        data = self.client.get(reverse("movie-list")).json()
        self.assertEqual([m["title"] for m in data], ["Aurora", "Põhjatäht"])

    def test_invalid_date_returns_400(self):
        self.assertEqual(self.client.get(reverse("movie-list"), {"date": "homme"}).status_code, 400)
        self.assertEqual(self.client.get(reverse("movie-list"), {"date": "2030-02-30"}).status_code, 400)


class ScreeningApiTests(ApiTestData):
    def test_list_contains_only_upcoming_screenings_in_order(self):
        data = self.client.get(reverse("screening-list")).json()
        self.assertEqual([s["id"] for s in data], [self.screening.id, self.later_screening.id])

    def test_screening_includes_movie_hall_and_cinema(self):
        screening = self.client.get(reverse("screening-list")).json()[0]
        self.assertEqual(screening["movie"]["title"], "Põhjatäht")
        self.assertEqual(screening["hall"]["name"], "Saal 1")
        self.assertEqual(screening["cinema"]["name"], "Kino Täht")

    def test_filter_by_movie(self):
        data = self.client.get(reverse("screening-list"), {"movie": self.other_movie.id}).json()
        self.assertEqual([s["id"] for s in data], [self.later_screening.id])

    def test_invalid_movie_filter_returns_400(self):
        self.assertEqual(self.client.get(reverse("screening-list"), {"movie": "x"}).status_code, 400)

    def test_filter_by_date(self):
        day = timezone.localdate(self.later_screening.starts_at).isoformat()
        data = self.client.get(reverse("screening-list"), {"date": day}).json()
        self.assertEqual([s["id"] for s in data], [self.later_screening.id])

    def test_filter_by_date_without_screenings_returns_empty_list(self):
        self.assertEqual(self.client.get(reverse("screening-list"), {"date": "2099-01-01"}).json(), [])

    def test_filter_by_movie_and_date(self):
        day = timezone.localdate(self.later_screening.starts_at).isoformat()
        data = self.client.get(reverse("screening-list"), {"movie": self.movie.id, "date": day}).json()
        self.assertEqual(data, [])

    def test_invalid_date_filter_returns_400(self):
        self.assertEqual(self.client.get(reverse("screening-list"), {"date": "homme"}).status_code, 400)


class DateFilterRangeTests(ApiTestData):
    """Kuupäeva filter on ajavahemik Eesti aja järgi, ka suveaja vahetuse päevadel."""

    @classmethod
    def setUpTestData(cls):
        super().setUpTestData()

        def screening(movie, *moment):
            starts_at = timezone.make_aware(datetime(*moment))
            return Screening.objects.create(
                movie=movie, hall=cls.hall, starts_at=starts_at, ends_at=starts_at + timedelta(hours=1), base_price=Decimal("9.50")
            )

        # 31.03.2030 läheb kell suveajale (päevas 23 tundi), 27.10.2030 talveajale (25 tundi)
        cls.spring_first = screening(cls.movie, 2030, 3, 31, 0, 0)
        cls.spring_last = screening(cls.movie, 2030, 3, 31, 22, 30)
        cls.spring_next_day = screening(cls.other_movie, 2030, 4, 1, 0, 0)
        cls.autumn_last = screening(cls.movie, 2030, 10, 27, 22, 0)
        cls.autumn_next_day = screening(cls.other_movie, 2030, 10, 28, 0, 15)

    def setUp(self):
        cache.clear()  # vastused ei tohi tulla eelmise testi vahemälust

    def ids(self, day):
        return [s["id"] for s in self.client.get(reverse("screening-list"), {"date": day}).json()]

    def test_day_boundaries_on_daylight_saving_days(self):
        self.assertEqual(self.ids("2030-03-31"), [self.spring_first.id, self.spring_last.id])
        self.assertEqual(self.ids("2030-04-01"), [self.spring_next_day.id])
        self.assertEqual(self.ids("2030-10-27"), [self.autumn_last.id])
        self.assertEqual(self.ids("2030-10-28"), [self.autumn_next_day.id])

    def test_movies_filter_uses_same_day_boundaries(self):
        titles = [m["title"] for m in self.client.get(reverse("movie-list"), {"date": "2030-04-01"}).json()]
        self.assertEqual(titles, ["Aurora"])

    def test_date_filter_sql_can_use_start_time_index(self):
        # `starts_at__date` annaks SQL-is (algus_aeg AT TIME ZONE ...)::date, mis ei kasuta indeksit
        for name in ("screening-list", "movie-list"):
            with CaptureQueriesContext(connection) as queries:
                self.client.get(reverse(name), {"date": "2030-03-31"})
            sql = " ".join(q["sql"] for q in queries.captured_queries)
            self.assertIn('"algus_aeg" >=', sql)
            self.assertNotIn("AT TIME ZONE", sql)


class GenreAndCinemaApiTests(ApiTestData):
    def test_genres_and_cinemas(self):
        self.assertEqual(self.client.get(reverse("genre-list")).json(), [{"id": self.drama.id, "name": "Draama"}])
        cinemas = self.client.get(reverse("cinema-list")).json()
        self.assertEqual(cinemas[0]["halls"][0]["name"], "Saal 1")


class ApiSafetyTests(ApiTestData):
    def test_no_user_booking_or_payment_endpoints(self):
        data = self.client.get(reverse("api-root")).json()
        self.assertEqual(set(data), {"movies", "genres", "cinemas", "screenings", "news", "reviews"})

    def test_anonymous_users_cannot_write(self):
        self.assertEqual(self.client.post(reverse("movie-list"), {"title": "Uus"}).status_code, 403)
        self.assertEqual(self.client.delete(reverse("movie-detail", args=[self.movie.id])).status_code, 403)


class EstonianOrderTests(ApiTestData):
    """Nimekirjad on eesti tähestiku järjekorras (SRS FR-1.1, FR-1.2)."""

    # Õige järjekord, andmebaasi lisatakse tagurpidi
    names = ["Pulm", "Põhi", "Saar", "Šokk", "Zoo", "Žanr", "Tuul", "Täht", "Vesi", "Õhk", "Äike", "Öö", "Ülo"]

    def setUp(self):
        cache.clear()

    def test_movies_genres_and_cinemas_are_in_estonian_order(self):
        Movie.objects.all().delete()
        Genre.objects.all().delete()
        for name in reversed(self.names):
            Movie.objects.create(title=name)
            Genre.objects.create(name=name)
            Cinema.objects.create(name=name)
        self.assertEqual([m["title"] for m in self.client.get(reverse("movie-list")).json()], self.names)
        self.assertEqual([g["name"] for g in self.client.get(reverse("genre-list")).json()], self.names)
        cinemas = [c["name"] for c in self.client.get(reverse("cinema-list")).json()]
        self.assertEqual([name for name in cinemas if name in self.names], self.names)

    def test_genres_of_a_movie_are_in_alphabetical_order(self):
        for name in ("Õudus", "Ulme", "Animatsioon"):
            MovieGenre.objects.create(movie=self.movie, genre=Genre.objects.create(name=name))
        expected = ["Animatsioon", "Draama", "Ulme", "Õudus"]
        detail = self.client.get(reverse("movie-detail", args=[self.movie.id])).json()
        self.assertEqual([g["name"] for g in detail["genres"]], expected)
        in_list = next(m for m in self.client.get(reverse("movie-list")).json() if m["id"] == self.movie.id)
        self.assertEqual([g["name"] for g in in_list["genres"]], expected)


class IdFilterTests(ApiTestData):
    def test_odd_ids_never_crash(self):
        # "²".isdigit() on Pythonis tõene, aga int("²") annab vea
        for name, parameter in (("screening-list", "movie"), ("review-list", "movie"), ("news-list", "cinema")):
            for value in ("²", "x", "-1", "1.5", "1 OR 1=1"):
                with self.subTest(name=name, value=value):
                    self.assertEqual(self.client.get(reverse(name), {parameter: value}).status_code, 400)
            with self.subTest(name=name, value="väga suur"):
                self.assertEqual(self.client.get(reverse(name), {parameter: "9" * 30}).status_code, 200)


class MovieGenreFilterTests(ApiTestData):
    def setUp(self):
        cache.clear()

    def titles(self, **filters):
        return [m["title"] for m in self.client.get(reverse("movie-list"), filters).json()]

    def test_shows_only_movies_of_the_genre(self):
        comedy = Genre.objects.create(name="Komöödia")
        MovieGenre.objects.create(movie=self.movie, genre=comedy)
        MovieGenre.objects.create(movie=self.other_movie, genre=comedy)
        self.assertEqual(self.titles(genre=self.drama.id), ["Põhjatäht"])
        self.assertEqual(self.titles(genre=comedy.id), ["Aurora", "Põhjatäht"])
        self.assertEqual(self.titles(), ["Aurora", "Põhjatäht"])

    def test_filtered_movie_still_shows_all_its_genres(self):
        comedy = Genre.objects.create(name="Komöödia")
        MovieGenre.objects.create(movie=self.movie, genre=comedy)
        movie = self.client.get(reverse("movie-list"), {"genre": comedy.id}).json()[0]
        self.assertEqual([g["name"] for g in movie["genres"]], ["Draama", "Komöödia"])

    def test_genre_and_date_work_together(self):
        day = timezone.localdate(self.screening.starts_at).isoformat()
        other_day = timezone.localdate(self.later_screening.starts_at).isoformat()
        self.assertEqual(self.titles(genre=self.drama.id, date=day), ["Põhjatäht"])
        self.assertEqual(self.titles(genre=self.drama.id, date=other_day), [])

    def test_unknown_genre_gives_empty_list_and_invalid_gives_400(self):
        self.assertEqual(self.titles(genre=999999), [])
        for value in ("draama", "-1", "1.5", "²"):
            with self.subTest(value=value):
                self.assertEqual(self.client.get(reverse("movie-list"), {"genre": value}).status_code, 400)


class MovieSearchTests(ApiTestData):
    def setUp(self):
        cache.clear()

    def titles(self, **filters):
        return [m["title"] for m in self.client.get(reverse("movie-list"), filters).json()]

    def add_screening(self, movie, cinema_name, starts_at):
        cinema, _ = Cinema.objects.get_or_create(name=cinema_name)
        hall, _ = Hall.objects.get_or_create(cinema=cinema, name="Saal 1", defaults={"capacity": 50})
        Screening.objects.create(
            movie=movie, hall=hall, starts_at=starts_at, ends_at=starts_at + timedelta(hours=2), base_price=Decimal("9.50")
        )
        return cinema

    def test_finds_part_of_title_in_any_case(self):
        for search in ("täht", "TÄHT", "PÕHJA", "  Põhjatäht  "):
            with self.subTest(search=search):
                self.assertEqual(self.titles(search=search), ["Põhjatäht"])
        self.assertEqual(self.titles(search="puudub"), [])

    def test_estonian_letters_can_be_typed_without_dots(self):
        Movie.objects.create(title="Öine Šokk Žürii")
        for search in ("pohjataht", "POHJA", "taht", "põhjataht"):
            with self.subTest(search=search):
                self.assertEqual(self.titles(search=search), ["Põhjatäht"])
        for search in ("oine", "sokk", "zurii", "ÖINE ŠOKK ŽÜRII"):
            with self.subTest(search=search):
                self.assertEqual(self.titles(search=search), ["Öine Šokk Žürii"])

    def test_empty_search_returns_all_movies(self):
        for search in ("", "   "):
            with self.subTest(search=search):
                self.assertEqual(self.titles(search=search), ["Aurora", "Põhjatäht"])

    def test_special_characters_are_plain_text(self):
        Movie.objects.create(title="100% kino")
        self.assertEqual(self.titles(search="%"), ["100% kino"])
        for search in ("_", "' OR 1=1 --", "\\"):
            with self.subTest(search=search):
                self.assertEqual(self.titles(search=search), [])
        self.assertEqual(self.client.get(reverse("movie-list"), {"search": "a\x00"}).status_code, 400)

    def test_search_is_not_cached(self):
        self.titles(search="täht")
        with self.assertNumQueries(2):  # filmid ja nende žanrid
            self.titles(search="täht")

    def test_cinema_shows_movies_with_upcoming_screening_there(self):
        now = timezone.now()
        other = self.add_screening(self.movie, "Teine kino", now + timedelta(days=1))
        self.add_screening(self.movie, "Teine kino", now + timedelta(days=2))  # film tuleb ikka ühe korra
        self.add_screening(self.other_movie, "Teine kino", now - timedelta(days=1))  # juba olnud
        self.assertEqual(self.titles(cinema=other.id), ["Põhjatäht"])
        self.assertEqual(self.titles(cinema=self.cinema.id), ["Aurora", "Põhjatäht"])

    def test_cinema_and_date_must_match_the_same_screening(self):
        # Põhjatäht on homme "Kino Tähes" ja alles viie päeva pärast "Teises kinos"
        other = self.add_screening(self.movie, "Teine kino", self.screening.starts_at + timedelta(days=4))
        day = timezone.localdate(self.screening.starts_at).isoformat()
        self.assertEqual(self.titles(cinema=self.cinema.id, date=day), ["Põhjatäht"])
        self.assertEqual(self.titles(cinema=other.id, date=day), [])

    def test_search_works_with_other_filters(self):
        self.assertEqual(self.titles(search="a", cinema=self.cinema.id), ["Aurora", "Põhjatäht"])
        self.assertEqual(self.titles(search="a", cinema=self.cinema.id, genre=self.drama.id), ["Põhjatäht"])

    def test_unknown_cinema_gives_empty_list_and_invalid_gives_400(self):
        for value in ("999999", "9" * 30):
            with self.subTest(value=value):
                self.assertEqual(self.titles(cinema=value), [])
        for value in ("kino", "-1", "1.5", "²"):
            with self.subTest(value=value):
                self.assertEqual(self.client.get(reverse("movie-list"), {"cinema": value}).status_code, 400)
