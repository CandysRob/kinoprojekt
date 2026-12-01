"""
Demoandmed Faker-teegiga.

Käivitab kõigepealt seed_dev_data (žanrid, filmid, kinod, saalid, istekohad,
seansid) ja lisab siis Fakeriga genereeritud kasutajad, broneeringud,
broneeritud kohad, maksed, arvustused ja uudised.

Faker kasutab Eesti lokaati (et_EE) ja kindlat seemet, nii et puhtast
andmebaasist tulevad alati samad andmed. Kui demokasutajad on juba olemas,
uusi ei lisata.
"""

import random
from datetime import timedelta
from io import StringIO

from django.contrib.auth.hashers import make_password
from django.core.cache import cache
from django.core.management import call_command
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone
from faker import Faker

from cinema.models import BookedSeat, Booking, Cinema, Movie, News, Payment, Review, Screening, User

SEED = 2026
DEMO_PREFIX = "demo_"  # demokasutajate kasutajanime algus, et neid ära tunda
DEMO_PASSWORD = "demo12345"

# (broneeringu staatus, makse staatus, tõenäosus)
BOOKING_STATUSES = [("makstud", "õnnestunud", 0.85), ("ootel", "ootel", 0.15)]
PAYMENT_METHODS = ["kaart", "pangalink", "kinkekaart"]

REVIEW_OPENINGS = {
    1: ["Kahjuks pettusin.", "Ei soovita.", "Raisatud õhtu."],
    2: ["Oli igav.", "Ootasin rohkem.", "Paar head hetke, aga üldiselt nõrk."],
    3: ["Keskmine film.", "Täitsa vaadatav.", "Ühe korra võib vaadata."],
    4: ["Hea film!", "Meeldis väga.", "Tasub vaatamist."],
    5: ["Suurepärane!", "Parim film sel aastal.", "Vaataks kohe uuesti."],
}
REVIEW_DETAILS = [
    "Näitlejad olid väga head.",
    "Lõpp tuli üllatusena.",
    "Muusika sobis hästi.",
    "Keskosa venis natuke.",
    "Pildikeel oli ilus.",
    "Lastele sobib hästi.",
    "Lugu oli etteaimatav.",
    "Saalis oli hea heli.",
]
NEWS_SENTENCES = [
    "Piletid on müügil kinokassas ja veebis.",
    "Seansid algavad tavapärasel ajal.",
    "Ootame teid kinno koos pere ja sõpradega.",
    "Hommikustel seanssidel kehtib soodushind.",
    "Lisainfo leiate kinokavast.",
    "Õpilastele ja pensionäridele kehtib sooduspilet.",
    "Saalis on uus heli- ja pildisüsteem.",
    "Kohtade arv on piiratud, seega tasub pilet varakult osta.",
    "Kinobaar on avatud pool tundi enne esimest seanssi.",
    "Täpsemad ajad on näha seansside lehel.",
]
NEWS_TITLES = [
    "Uus film kavas: {movie}",
    "{cinema} pikendab lahtiolekuaegu",
    "Soodushinnaga hommikuseansid",
    "Esilinastus: {movie}",
    "{cinema} saalis on uued toolid",
    "Kinokuu algab",
    "Perepäev kinos",
    "Filmiõhtu: {movie}",
]


class Command(BaseCommand):
    help = "Täidab andmebaasi Fakeriga genereeritud demoandmetega (kasutajad, broneeringud, maksed, arvustused, uudised)."

    def add_arguments(self, parser):
        parser.add_argument("--days", type=int, default=7, help="Mitme päeva seansid luua (vaikimisi 7).")
        parser.add_argument("--users", type=int, default=60, help="Demokasutajate arv (vaikimisi 60).")
        parser.add_argument("--bookings", type=int, default=150, help="Broneeringute arv (vaikimisi 150).")
        parser.add_argument("--reviews", type=int, default=120, help="Arvustuste arv (vaikimisi 120).")
        parser.add_argument("--news", type=int, default=15, help="Uudiste arv (vaikimisi 15).")

    @transaction.atomic
    def handle(self, *args, days, users, bookings, reviews, news, **options):
        # 1. Põhiandmed (filmid, kinod, saalid, istekohad, seansid)
        call_command("seed_dev_data", days=days, stdout=StringIO())

        if User.objects.filter(username__startswith=DEMO_PREFIX).exists():
            self.stdout.write("Demoandmed on juba olemas, uusi ei lisatud.")
            self.report()
            return

        self.fake = Faker("et_EE")
        self.fake.seed_instance(SEED)
        self.rng = random.Random(SEED)
        self.now = timezone.now()

        demo_users = self.create_users(users)
        self.create_bookings(bookings, demo_users)
        self.create_reviews(reviews, demo_users)
        self.create_news(news, demo_users)
        # bulk_create ei saada signaale, seega tühjendame API vahemälu ise (vt cinema/signals.py)
        cache.clear()
        self.report()

    def create_users(self, count):
        password = make_password(DEMO_PASSWORD)  # üks räsi kõigile, sest räsimine on aeglane
        users = []
        for _ in range(count):
            first_name = self.fake.first_name()
            last_name = self.fake.last_name()
            users.append(
                User(
                    username=f"{DEMO_PREFIX}{self.fake.unique.user_name()}",
                    first_name=first_name,
                    last_name=last_name,
                    email=self.fake.unique.email(),
                    phone_number=self.fake.numerify("+372 5### ####"),  # et_EE lokaadil pole Eesti telefoninumbreid
                    # sünnikuupäev puudub umbes igal kümnendal (väli on nullable)
                    date_of_birth=None if self.rng.random() < 0.1 else self.fake.date_of_birth(minimum_age=12, maximum_age=80),
                    password=password,
                )
            )
        return User.objects.bulk_create(users)

    def create_bookings(self, count, users):
        screenings = list(Screening.objects.select_related("hall"))
        seats_by_hall = {}
        taken = {}  # seansi id -> juba broneeritud istekohtade id-d

        for _ in range(count):
            screening = self.rng.choice(screenings)
            hall_seats = seats_by_hall.setdefault(screening.hall_id, list(screening.hall.seats.values_list("id", flat=True)))
            used = taken.setdefault(screening.id, set())
            free = [seat_id for seat_id in hall_seats if seat_id not in used]
            if not free:
                continue
            chosen = self.rng.sample(free, min(len(free), self.rng.randint(1, 4)))
            used.update(chosen)

            status, payment_status = self.pick_status()
            created_at = self.fake.date_time_between(
                start_date=min(screening.starts_at, self.now) - timedelta(days=14),
                end_date=min(screening.starts_at, self.now),
                tzinfo=timezone.get_current_timezone(),
            )
            booking = Booking.objects.create(
                user=self.rng.choice(users),
                screening=screening,
                status=status,
                total=screening.base_price * len(chosen),
                created_at=created_at,
            )
            BookedSeat.objects.bulk_create(
                [BookedSeat(booking=booking, screening=screening, seat_id=seat_id, price=screening.base_price) for seat_id in chosen]
            )
            paid = payment_status != "ootel"
            Payment.objects.create(
                booking=booking,
                amount=booking.total,
                method=self.rng.choice(PAYMENT_METHODS),
                status=payment_status,
                reference=self.fake.bothify("PAY-########") if paid else None,
                paid_at=created_at + timedelta(minutes=self.rng.randint(1, 10)) if paid else None,
            )

    def pick_status(self):
        roll = self.rng.random()
        for status, payment_status, weight in BOOKING_STATUSES:
            if roll < weight:
                return status, payment_status
            roll -= weight
        return BOOKING_STATUSES[0][:2]

    def create_reviews(self, count, users):
        movies = list(Movie.objects.filter(release_date__lte=timezone.localdate()))
        pairs = [(user, movie) for user in users for movie in movies]
        self.rng.shuffle(pairs)
        reviews = []
        for user, movie in pairs[:count]:  # üks kasutaja hindab ühte filmi ainult korra
            rating = self.rng.choices([1, 2, 3, 4, 5], weights=[1, 2, 4, 6, 4])[0]
            comment = None
            if self.rng.random() < 0.8:  # mõni jätab ainult hinde
                comment = " ".join([self.rng.choice(REVIEW_OPENINGS[rating]), *self.rng.sample(REVIEW_DETAILS, 2)])
            reviews.append(
                Review(
                    user=user,
                    movie=movie,
                    rating=rating,
                    comment=comment,
                    created_at=self.fake.date_time_between(start_date="-30d", tzinfo=timezone.get_current_timezone()),
                )
            )
        Review.objects.bulk_create(reviews)

    def create_news(self, count, users):
        cinemas = list(Cinema.objects.all())
        movies = list(Movie.objects.all())
        news = []
        for _ in range(count):
            cinema = self.rng.choice(cinemas) if self.rng.random() < 0.6 else None  # None = kõigile kinodele
            title = self.rng.choice(NEWS_TITLES).format(
                movie=self.rng.choice(movies).title, cinema=cinema.name if cinema else "Kino"
            )
            created_at = self.fake.date_time_between(start_date="-60d", tzinfo=timezone.get_current_timezone())
            news.append(
                News(
                    cinema=cinema,
                    author=self.rng.choice(users),
                    title=title,
                    body="\n\n".join(" ".join(self.rng.sample(NEWS_SENTENCES, 3)) for _ in range(2)),
                    image_url=self.fake.image_url() if self.rng.random() < 0.5 else None,
                    # umbes iga viies on mustand (published_at = null)
                    published_at=None if self.rng.random() < 0.2 else created_at + timedelta(hours=self.rng.randint(1, 48)),
                    created_at=created_at,
                )
            )
        News.objects.bulk_create(news)

    def report(self):
        counts = {
            "kasutajat": User.objects.count(),
            "seanssi": Screening.objects.count(),
            "broneeringut": Booking.objects.count(),
            "broneeritud kohta": BookedSeat.objects.count(),
            "makset": Payment.objects.count(),
            "arvustust": Review.objects.count(),
            "uudist": News.objects.count(),
        }
        self.stdout.write(self.style.SUCCESS("Valmis: " + ", ".join(f"{n} {name}" for name, n in counts.items()) + "."))
