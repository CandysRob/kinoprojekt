# Kinoprojekt

Selles repos on kinoprojekti veebirakendus (Django + Vue), andmebaasi struktuur
ja backendi valiku võrdlus.

- [`project.sql`](project.sql) – andmebaasi struktuur (PostgreSQL)
- see fail – käivitamine, backendi keel, ORM-id ja raamistikud
- [`docs/ROADMAP.md`](docs/ROADMAP.md) – mis töötab, mis on pooleli ja mis järjekorras edasi teha
- [`docs/TEAM_WORK_PLAN.md`](docs/TEAM_WORK_PLAN.md) – kuidas töö kahe vahel jaguneb ja kes mida üle vaatab
- `config/` – Django projekti seaded ja URL-id
- `cinema/` – mudelid, API, admin-paneel, arendusandmete käsk ja testid
- `frontend/` – Vue 3 + Vite kasutajaliides

| Teenus | Aadress |
| --- | --- |
| Kasutajaliides (Vue) | <http://localhost:5173/> |
| API | <http://localhost:8000/api/> |
| Admin-paneel | <http://localhost:8000/admin/> |
| Tervisekontroll | <http://localhost:8000/health/> |

Lehed: **Filmid** (`/`), **filmi leht** (`/filmid/5`), **Seansid** (`/seansid`),
**Kinod** (`/kinod`), **Uudised** (`/uudised`), **Registreeru** (`/registreeru`), **Logi sisse**
(`/logi-sisse`), **seansi kohakaart** (`/seansid/5`) ning ainult sisselogitud
kasutajale **Minu konto** (`/konto`), **Minu broneeringud**
(`/minu-broneeringud`) ja **broneeringu leht** (`/minu-broneeringud/7`), kus saab maksta.

### Kuidas film andmebaasist ekraanile jõuab

```
PostgreSQL tabel "filmid"
  -> cinema/models.py           Movie (db_table = "filmid")
  -> cinema/api_views.py        MovieViewSet: Movie.objects... (ORM päring)
  -> cinema/serializers.py      MovieListSerializer: Python objekt -> JSON
  -> cinema/api_urls.py         aadress /api/movies/
  -> frontend/vite.config.js    Vite suunab /api päringud Djangole
  -> frontend/src/api.js        fetchMovies() teeb päringu
  -> frontend/src/views/FilmsView.vue   films.value = [...]
  -> frontend/src/components/FilmCard.vue  üks kaart filmi kohta
```

Uue välja näitamiseks lisa see serializeri `fields` nimekirja ja seejärel
Vue komponenti. Näiteks keel on serializeris juba olemas, seega piisab
`FilmCard.vue` faili lisamisest: `{{ film.language }}`.

## Käivitamine Dockeriga (soovitatav)

Vaja on ainult Docker Desktopi.

1. Tee seadete fail ja muuda selles `DJANGO_SECRET_KEY` ja `POSTGRES_PASSWORD`:

   ```bash
   cp .env.example .env
   ```

   `.env` on `.gitignore`'is, seda reposse ei panda. Uue võtme saad käsuga, mis
   on kirjas `.env.example` failis.

2. Käivita andmebaas, backend ja frontend:

   ```bash
   docker compose up -d --build
   ```

   Backend käivitub alles siis, kui andmebaas on valmis, ja frontend alles siis,
   kui backend vastab. Olekut näeb käsuga `docker compose ps`.

3. Loo tabelid (migratsioonid) ja täida andmebaas demoandmetega (seeder):

   ```bash
   docker compose exec backend uv run python manage.py migrate
   docker compose exec backend uv run python manage.py seed_demo_data
   ```

   Seeder kirjutab lõpus, mitu rida igas tabelis on (vt [Demoandmed](#demoandmed)).

4. Ava <http://localhost:5173/>. Admin-paneeli jaoks loo kasutaja:

   ```bash
   docker compose exec backend uv run python manage.py createsuperuser
   ```

Koodi muudatused jõuavad konteineritesse kohe (kaust on kaardistatud), Django
ja Vite laevad end ise uuesti. Uue Pythoni või npm-i sõltuvuse järel tee
`docker compose up -d --build`.

Andmebaasi andmed on Dockeri volume'is `pgdata` ja jäävad alles ka pärast
`docker compose down`. Parool määratakse ainult andmebaasi esimesel loomisel.
Kui muudad hiljem `POSTGRES_PASSWORD`-i, tuleb andmed kustutada käsuga
`docker compose down -v` (see kustutab kogu andmebaasi).

### Puhtast seisust uuesti

Nii saab kontrollida, et andmebaas tekib README järgi nullist koos
demoandmetega:

```bash
docker compose down -v          # kustutab konteinerid ja andmebaasi volume'i
docker compose up -d --build
docker compose exec backend uv run python manage.py migrate
docker compose exec backend uv run python manage.py seed_demo_data
```

## Käivitamine ilma Dockerita

Vaja on [uv](https://docs.astral.sh/uv/), Node.js 20.19+ ja PostgreSQL 16
(näiteks ainult andmebaas Dockerist: `docker compose up -d db`).

```bash
uv sync
uv run python manage.py migrate
uv run python manage.py seed_demo_data
uv run python manage.py runserver
```

Teises terminalis:

```bash
cd frontend
npm install
npm run dev
```

Vite suunab `/api` päringud aadressile `http://127.0.0.1:8000`, seega CORS-i
seadistust pole vaja. Teise aadressi jaoks määra `API_PROXY_TARGET`.

## Demoandmed

```bash
uv run python manage.py seed_demo_data                          # kõik demoandmed
uv run python manage.py seed_demo_data --days 14 --bookings 300 # rohkem andmeid
```

Seeder (`cinema/management/commands/seed_demo_data.py`) teeb kaks asja:

1. Käivitab `seed_dev_data`, mis loob žanrid, filmid, kinod, saalid,
   istekohad ja seansid (iga saal, iga päev, seansid ei kattu).
2. Genereerib [Faker](https://faker.readthedocs.io/)-teegiga (Eesti lokaat
   `et_EE`) kasutajad, broneeringud, broneeritud kohad, maksed, arvustused ja
   uudised.

Vaikimisi tulemus puhtas andmebaasis:

| Tabel | Ridu |
| --- | --- |
| `user` | 60 |
| `seansid` | ~240 |
| `broneeringud` | 150 |
| `broneeritud_kohad` | ~370 |
| `maksed` | 150 |
| `arvustused` | 120 |
| `uudised` | 15 |

Seosed on õiged: iga välisvõti viitab olemasolevale reale. Broneeritud koht
on alati sama seansi saalis ja üks koht on seansil müüdud ainult korra.
Broneeringu summa on kohtade hindade summa ja igal broneeringul on makse.
Üks kasutaja hindab üht filmi ainult korra. Nullable väljad on osaliselt
tühjad, näiteks osal kasutajatel puudub sünnikuupäev, ootel maksetel
maksmise aeg ja mustanditel avaldamise aeg. Seda kontrollib
`cinema/test_seed_demo.py`.

Fakeril on kindel seeme, nii et puhtast andmebaasist tulevad alati samad
andmed. Korduval käivitamisel demokasutajaid, broneeringuid jne juurde ei
tule. Uute andmete jaoks tee [puhas algus](#puhtast-seisust-uuesti).

Kõigi demokasutajate kasutajanimi algab `demo_` ja parool on `demo12345`.

Filmid on päris: 16.12.2026 Apollo Kino ja Cinamon Kosmose kavast
(`cinema/demo_movies.py`). Plakatid ja treilerid on lingid, mitte failid repos.
Kinod, saalid, seansid, kasutajad ja arvustused on väljamõeldud. Kui andmebaasis
on veel vanad väljamõeldud filmid, tee [puhas algus](#puhtast-seisust-uuesti),
sest seeder olemasolevaid filme ei kustuta.

Ainult filmid, kinod, saalid ja seansid ilma Fakerita:

```bash
uv run python manage.py seed_dev_data            # 7 päeva seansse
uv run python manage.py seed_dev_data --days 14  # rohkem päevi
```

## API

Avalik API on ainult lugemiseks. Kasutajate, broneeringute ja maksete andmeid
see ei näita. Kirjutada saab ainult sisselogitult: oma [konto](#kasutaja-konto),
[broneerimine ja maksmine](#broneerimine-ja-maksmine) ning arvustused.

| Otspunkt | Mida tagastab |
| --- | --- |
| `GET /api/movies/` | kõik filmid koos žanritega; `?search=` otsib pealkirja osa järgi (täpitähti pole vaja: `pohjataht` leiab „Põhjatäht”), `?genre={id}`, `?cinema={id}` (selles kinos on tulevane seanss) ja `?date=AAAA-KK-PP` filtreerivad, ka koos |
| `GET /api/movies/{id}/` | üks film koos kirjelduse, treileri ja keskmise hindega (`average_rating`) |
| `GET /api/genres/` | kõik žanrid |
| `GET /api/cinemas/` | kõik kinod koos saalidega |
| `GET /api/screenings/` | tulevased seansid koos filmi, saali ja kinoga; `?movie={id}` näitab ühe filmi seansse |
| `GET /api/news/` | 20 uusimat avaldatud uudist; `?cinema={id}` näitab selle kino ja kõigi kinode uudiseid |
| `GET /api/news/{id}/` | üks avaldatud uudis (mustand annab `404`) |
| `GET /api/reviews/?movie={id}` | ühe filmi 50 uusimat arvustust; kirjutajast ainult eesnimi ja perekonnanime esitäht |
| `POST /api/reviews/` | lisab sisselogitud kasutaja arvustuse (`movie`, `rating` 1–5, `comment` valikuline); igale filmile üks |

Nimekirjad on tavalised JSON-massiivid. Puuduva kirje korral tuleb vastus
`404`, vigase `movie` väärtuse korral `400`.

### Kasutaja konto

| Otspunkt | Mida teeb |
| --- | --- |
| `GET /api/auth/me/` | sisselogitud kasutaja enda andmed või `{"user": null}` |
| `PATCH /api/auth/me/` | muudab enda nime, e-posti, telefoni või sünnikuupäeva |
| `POST /api/auth/register/` | loob konto ja logib sisse (`201`); vigased väljad annavad `400` koos iga välja teatega |
| `POST /api/auth/login/` | logib sisse; vale kasutajanimi, vale parool ja mitteaktiivne konto annavad sama teate |
| `POST /api/auth/logout/` | logib välja |

Kasutame Django seanssi (küpsis `sessionid`), mitte tokeneid: brauser saadab
küpsise ise kaasa ja JavaScript seda lugeda ei saa. Iga muutev päring vajab CSRF-märki
päises `X-CSRFToken`, muidu on vastus `403`. Märgi annab `GET /api/auth/me/`
ja selle lisab `frontend/src/api.js` (`sendJson`).

Parooli reeglid on failis `config/settings.py` (`AUTH_PASSWORD_VALIDATORS`):
vähemalt 8 märki, mitte ainult numbrid, mitte levinud ega kasutajanime, nime
või e-posti sarnane.

Uue lehe saab teha ainult sisselogitud kasutajale, kui lisada selle teele
failis `frontend/src/router.js` `meta: { requiresAuth: true }`. Külastaja
suunatakse siis sisselogimise lehele ja pärast sisselogimist tagasi. See on
ainult mugavus: andmeid peab kaitsma ka API vaade (`IsAuthenticated`).

Testid: `cinema/test_auth.py`.

### Broneerimine ja maksmine

Ainult sisselogitud kasutajale (muidu `403`). Igaüks näeb ainult enda
broneeringuid, võõras broneering annab `404`.

| Otspunkt | Mida teeb |
| --- | --- |
| `GET /api/bookings/` | enda broneeringud, uusimad ees |
| `GET /api/bookings/{id}/` | üks enda broneering |
| `POST /api/bookings/` | `{"screening": 5, "seats": [12, 13]}` broneerib 1–10 kohta (`201`, olek `ootel`); alanud seanss annab `400`, juba võetud koht `409` |
| `POST /api/bookings/{id}/payments/` | `{"method": "kaart"}` või `"pangalink"` maksab ootel broneeringu |
| `POST /api/bookings/{id}/cancel/` | tühistab ootel broneeringu ja vabastab kohad; makstud broneering annab `409` |

**Topeltbroneering.** Broneering ja selle kohad salvestatakse ühes tehingus
(`transaction.atomic`). Kas koht on vaba, otsustab andmebaasi piirang
`unique_booked_seat_per_screening`, mitte eelnev päring. Seega kahest
samaaegsest broneeringust õnnestub täpselt üks ja teisest ei salvestata midagi.

**Makse.** Iga katse on eraldi rida tabelis `maksed`. Õnnestunud makse
(`õnnestunud`) muudab broneeringu olekuks `makstud`. Ebaõnnestunud või
katkestatud makse (`ebaõnnestunud`, `tühistatud`) järel jääb broneering ootele
ja saab uuesti proovida. Ka siis on vastus `201`, sest makse salvestati; tulemus
on väljal `payment.status`. Alanud seansi broneeringut maksta ei saa.

Makseteenust pole veel valitud, seega on kasutusel **testmakse**
(`cinema/payment_provider.py`): raha ei liigu ja tulemuse valib kasutaja ise
(`test_result`). Avalikku serverisse seda nii panna ei tohi.

**Aegumine.** Maksmata broneeringu kohti hoitakse 15 minutit (`BOOKING_HOLD`
failis `cinema/models.py`), tähtaeg on vastuses väljal `expires_at`. Seejärel on
kohad kaardil vabad ja broneeringu olek muutub `tühistatud`. Eraldi taustatööd
pole vaja: aegunud broneeringud tühistatakse siis, kui keegi broneerib samale
seansile või kui omanik oma broneeringuid vaatab. Seni on admin-paneelis nende
olek veel `ootel`. Sama kehtib broneeringule, mille töötaja teeb admin-paneelis
olekuga `ootel`.

**Tühistamine.** Kasutaja saab tühistada ainult maksmata broneeringu, töötaja
admin-paneelis iga broneeringu. Tühistatud broneeringu read tabelist
`broneeritud_kohad` kustutatakse, sest piirang lubab kohale ainult ühe rea.
Raha tagastamist pole (SRS Q8 on lahtine).

Testid: `cinema/test_bookings.py`, `cinema/test_booking_expiry.py` ja
`cinema/test_payments.py`.

## Indeksid

Indeksid on lisatud mudelite `Meta.indexes` kaudu (`cinema/models.py`,
migratsioon `0002_search_and_sort_indexes.py`). Primaar- ja välisvõtmetel
(näiteks `seansid.filmi_id`) ning unikaalsetel piirangutel on indeks juba olemas.

| Indeks | Veerg | Kes seda kasutab |
| --- | --- | --- |
| `movie_title_idx` | `filmid.pealkiri` | `GET /api/movies/` ja leht **Filmid** (`/`): filmid sorteeritakse pealkirja järgi |
| `movie_release_date_idx` | `filmid.väljalaskekuupäev` | admini filmide nimekirja sorteerimine kuupäeva järgi ja plaanitud „uusimad filmid” päring |
| `genre_name_idx` | `žanrid.nimi` | `GET /api/genres/`: žanrid sorteeritakse nime järgi |
| `cinema_name_idx` | `kino.kino_nimi` | `GET /api/cinemas/`: kinod sorteeritakse nime järgi |
| `screening_starts_at_idx` | `seansid.algus_aeg` | `GET /api/screenings/` ja leht **Seansid** (`/seansid`): ainult tulevased seansid (`algus_aeg >= praegu`), sorteeritud algusaja järgi; ka admini kuupäevafilter |
| `screening_movie_starts_idx` | `seansid.filmi_id, algus_aeg` | `GET /api/screenings/?movie=5` ja **filmi leht** (`/filmid/5`): ühe filmi tulevased seansid algusaja järjekorras ühe indeksiotsinguga |
| `news_published_at_idx` | `uudised.avaldatud` (kahanev) | `GET /api/news/` ja leht **Uudised** (`/uudised`): 20 uusimat avaldatud uudist (`avaldatud <= praegu ORDER BY avaldatud DESC LIMIT 20`) |
| `review_movie_created_idx` | `arvustused.filmi_id, loodud` (kahanev) | `GET /api/reviews/?movie=5` ja **filmi leht** (`/filmid/5`): ühe filmi uusimad arvustused ilma eraldi sorteerimiseta |

Uudiste indeksi mõju mõõdetud 200 000 uudisega (`EXPLAIN ANALYZE`, sama päring
mis `/api/news/`):

| | Plaan | Aeg |
| --- | --- | --- |
| indeksiga | `Index Scan using news_published_at_idx`, loeb ainult 20 rida | 0,018 ms |
| ilma indeksita | `Parallel Seq Scan` + `Sort`, loeb läbi kõik 200 000 rida | 15,2 ms |

Testid `cinema/test_news_reviews.py` (`NewIndexTests`) kontrollivad
`EXPLAIN`-iga, et uudiste ja arvustuste päringud kasutavad oma indeksit.

Indeksit ei lisatud veergudele, millel on vähe erinevaid väärtusi, näiteks
`filmid.väikeväärtus` (tõene/väär) ja `broneeringud.staatus`: seal loeks
andmebaas niikuinii suure osa tabelist. Otsing pealkirja järgi adminis ja lehel
**Filmid** (`icontains`, SQL `LIKE '%...%'`) tavalist B-puu indeksit ei kasuta.
Filme on vähe, seega loeb andmebaas selleks läbi kogu tabeli.

## Vahemälu plaan

Vahemällu sobivad avalikud nimekirjad, mida loetakse palju ja muudetakse harva
(muudatused tulevad admin-paneelist). Vastus on kõigile kasutajatele sama.

| Päring / leht | Kui kauaks | Millal tühistada |
| --- | --- | --- |
| `GET /api/movies/` – leht **Filmid** | 10 min | filmi, žanri või filmi žanri lisamisel, muutmisel või kustutamisel |
| `GET /api/genres/` | 1 h | žanri lisamisel, muutmisel või kustutamisel |
| `GET /api/cinemas/` | 1 h | kino või saali lisamisel, muutmisel või kustutamisel |
| `GET /api/screenings/` – leht **Seansid** (tänased ja järgmised seansid) | 1 min | seansi lisamisel, muutmisel või kustutamisel; ka filmi, saali või kino muutmisel, sest seansi juures on nende nimed |
| `GET /api/screenings/?movie=5` – **filmi leht** | 1 min | samad juhud mis eelmisel real |
| `GET /api/news/` ja `?cinema=2` – leht **Uudised** | 5 min | uudise lisamisel, muutmisel (ka avaldamisel) või kustutamisel; kino muutmisel |
| `GET /api/reviews/?movie=5` – **filmi leht**, arvustused | 10 min | selle filmi arvustuse lisamisel, muutmisel või kustutamisel (teiste filmide kirjed jäävad alles) |

Seansside aeg on lühike, sest nimekiri näitab ainult tulevasi seansse: juba
alanud seanss võib nimekirjas olla kuni ühe minuti kauem. Samamoodi võib
tulevikku ajastatud uudis ilmuda kuni 5 minutit hiljem.

Arvustusi lisatakse sagedamini kui filme või uudiseid, seega nende puhul ei
tühjendata kogu vahemälu, vaid kustutatakse ainult selle filmi kirje
(`api:review:list:5`).

Kino filtriga filmide nimekirjas (`?cinema=2`) võib film olla kuni 10 minutit
pärast selle viimase seansi algust.

Vahemällu **ei panda**:

- filmide otsingut (`?search=`) – otsingutekste on lõputult palju ja sama teksti küsitakse harva uuesti;
- kasutaja enda andmeid (broneeringud, maksed, profiil) – need on igal kasutajal erinevad;
- seansi vabu kohti, kui need API-sse lisatakse. Kui neid siiski vahemällu
  panna, siis ainult mõneks sekundiks ja **pileti broneerimisel või
  tühistamisel** tuleb selle seansi kirje kohe kustutada, muidu näeb kasutaja
  juba müüdud kohta vabana.

### Kuidas vahemälu töötab

Plaani tabel on koodis olemas. Kasutusel on Django oma vahemälu
(`django.core.cache`):

- **Kus andmed on:** ilma Dockerita failides (kaust `.cache/`, gitis ei ole),
  Dockeris Redises (`docker-compose.yml` teenus `redis`). Valiku teeb
  `config/settings.py`: kui keskkonnamuutuja `REDIS_URL` on olemas, kasutatakse
  Redist. Koodi pole vaja muuta.
- **Vahemällu panek:** `cinema/api_views.py` klass `CachedListMixin`. Esimene
  päring loeb andmebaasist ja salvestab vastuse, järgmised saavad selle
  vahemälust ilma andmebaasi päringuta. Iga filmi seanssidel (`?movie=5`) on oma kirje.
- **Tühistamine:** `cinema/signals.py`. Filmi, žanri, filmi žanri, kino, saali,
  seansi või uudise salvestamisel või kustutamisel tühjendatakse kogu vahemälu.
  Andmeid muudetakse harva, seega on see lihtsam kui iga võtme eraldi otsimine.
  Arvustuse muutmisel kustutatakse ainult selle filmi arvustuste kirje.
  `seed_demo_data` tühjendab vahemälu ise, sest `bulk_create` signaale ei saada.
- **Testid:** `cinema/test_cache.py` ja `cinema/test_news_reviews.py`.

Redise sisu vaatamine Dockeris:

```bash
docker compose exec redis redis-cli keys '*'
```

## Testid ja kontrollid

```bash
uv run python manage.py test                       # backend ja API
uv run python manage.py makemigrations --check     # mudelid ja migratsioonid on kooskõlas
cd frontend && npm run build                       # frontend kompileerub
```

Dockeris: `docker compose exec backend uv run python manage.py test`.

### Mudelid ja `project.sql`

Tabelid luuakse Django migratsioonidega (`cinema/migrations/`), mitte
`project.sql`-ist. Mudelites on ingliskeelsed nimed, andmebaasis jäävad
`db_table` ja `db_column` abil samad eestikeelsed tabelid ja veerud.
Skeemi muutmiseks muuda `cinema/models.py` ja tee uus migratsioon:

```bash
uv run python manage.py makemigrations
uv run python manage.py migrate
```

Erinevused `project.sql`-iga:

- Tabelis `user` on Django sisselogimise jaoks lisaveerud `last_login`,
  `is_active`, `is_staff` ja `is_superuser`, veerg `user` (kasutajanimi) on
  unikaalne ja `password_hash` hoiab Django parooliräsi. Õiguste jaoks tekivad
  ka tabelid `user_groups` ja `user_user_permissions`.
- Kustutamise reegleid (`on delete cascade` jne) täidab Django, mitte
  andmebaas. Django kaudu kustutades on tulemus sama, aga otse SQL-iga
  (nt DataGripis) ei saa rida kustutada, kui sellele viitavad teised read.
- Arvustuse hinde piirang on nimega `review_rating_between_1_and_5`.

Filmi pealkiri, žanri nimi ja kino nimi kasutavad sorteerimisreeglit
`et-x-icu` (eesti tähestik). Ilma selleta sorteeriks PostgreSQL õ, ä, ö ja ü
nagu tavalisi täishäälikuid.

#### Kui migratsioon `0004_screening_no_overlap` annab vea

Piirangut ei saa lisada, kui andmebaasis on juba kattuvaid seansse. Need
leiab selle päringuga (muuda või kustuta üks igast paarist admin-paneelis ja
käivita `migrate` uuesti):

```sql
select a.id, b.id, a.saali_id, a.algus_aeg, a.lopu_aeg, b.algus_aeg, b.lopu_aeg
from seansid a
join seansid b on a.saali_id = b.saali_id and a.id < b.id
where a.algus_aeg < b.lopu_aeg and b.algus_aeg < a.lopu_aeg;
```

## Andmebaasi struktuur

Andmebaasis on järgmised tabelid:

- `user` – kasutajad (sünnikuupäev, mitte vanus, sest vanus muutub iga päev)
- `kino`, `kinosaalid`, `istekohad` – kinod, nende saalid ja saalide kohad
- `filmid`, `žanrid`, `filmid_zanrid` – filmid ja žanrid (mitu-mitmele seos)
- `seansid` – milline film, mis saalis ja mis ajal
- `broneeringud`, `broneeritud_kohad` – kasutaja broneering ja selle kohad
- `maksed` – broneeringu maksed
- `arvustused` – kasutajate hinnangud filmidele (1–5)
- `uudised` – kino teadaanded

Olulisemad piirangud:

- istekoht on saalis kordumatu rea ja numbri järgi;
- sama koht saab ühel seansil olla broneeritud ainult üks kord;
- seansi lõpp peab olema pärast algust;
- ühes saalis ei tohi seansid ajaliselt kattuda, järgmine võib alata täpselt
  eelmise lõpus (`screening_no_overlap_in_hall`);
- arvustuse hinne on vahemikus 1–5.

Väljad, mis võivad olla tühjad (`null`), on näiteks filmi kirjeldus, kasutaja
sünnikuupäev, makse aeg (pole veel makstud) ja uudise avaldamise aeg (mustand).
Backend peab nende puhul arvestama, et väärtust ei pruugi olla.

## Valitud keel: Python

Valisime backendi keeleks Pythoni. Põhjused:

- Python on loetav ja lihtne õppida, nii et mõlemad saame koodist hästi aru.
- Pythonis on mitu küpset veebiraamistikku ja ORM-i, mis toetavad nii
  PostgreSQL-i kui MariaDB/MySQL-i. Kui peaksime andmebaasi vahetama, ei pea
  keelt vahetama.
- Testandmete genereerimiseks on olemas Faker.

Meie andmebaas on PostgreSQL 16. Kõik allpool võrreldud variandid toetavad
nii PostgreSQL-i kui MariaDB/MySQL-i.

## Variandid

### 1. Django + Django ORM

Django on "kõik ühes" raamistik: selles on olemas ORM, migratsioonid,
admin-paneel, kasutajate autentimine, vormide valideerimine ja testimise
tööriistad. Tabelid kirjeldatakse Pythoni klassidena (`models.py`) ja Django
genereerib nende põhjal migratsioonid.

**Plussid meie projekti jaoks**

- Migratsioonid on sisse ehitatud: `makemigrations` ja `migrate`. Kui lisame
  näiteks uue tabeli, piisab mudeli lisamisest.
- Kuna tegime SQL-i enne valmis, on oluline, et ORM saaks olemasoleva skeemiga
  kohaneda. Käsk `inspectdb` loeb olemasolevast andmebaasist mudelid sisse ja
  `db_table` / `db_column` lubavad hoida Pythonis ingliskeelseid nimesid
  (`title`), aga andmebaasis eestikeelseid (`pealkiri`).
- Piirangud, mida kino vajab (koht on seansil broneeritud ainult üks kord,
  seansi lõpp on pärast algust), saab kirjutada otse mudelisse
  (`UniqueConstraint`, `CheckConstraint`).
- Admin-paneel annab kohe võimaluse filme, seansse, saale ja uudiseid käsitsi
  lisada, ilma et peaks selleks eraldi kasutajaliidest tegema.
- Dokumentatsioon on väga põhjalik ja kogukond suur, enamikule vigadele leiab
  vastuse.

**Miinused**

- Raamistik on suur ja sellel on oma kindel viis asjade tegemiseks. Alguses
  tuleb õppida, kuhu mis fail käib.
- JSON API jaoks on vaja lisaks Django REST Frameworki (või käsitsi
  `JsonResponse`), sest Django ise on mõeldud pigem HTML-lehtede jaoks.
- Migratsioonid eeldavad, et skeemi omanik on Django. Kui muudame tabelit
  DataGripis käsitsi, lähevad mudelid ja andmebaas lahku.

### 2. FastAPI + SQLAlchemy + Alembic

FastAPI on kerge ja kiire API-raamistik. Andmebaasiga ise ei tegele, selle
jaoks kasutatakse SQLAlchemy ORM-i ja migratsioonideks Alembicut. Sisend- ja
väljundandmed kirjeldatakse Pydanticu mudelitega ning API dokumentatsioon
(Swagger) tekib automaatselt.

**Plussid meie projekti jaoks**

- Kui frontend vajab ainult JSON API-t, on FastAPI just selleks tehtud.
  Automaatne Swaggeri leht teeb API testimise lihtsaks.
- SQLAlchemy on väga paindlik: keerulisemad päringud, näiteks "vabad kohad
  sellel seansil", saab kirjutada peaaegu nagu SQL-i.
- SQLAlchemy oskab olemasolevat andmebaasi sisse lugeda (automap või
  `sqlacodegen`), mis sobib, kui SQL on enne valmis.

**Miinused**

- Tuleb kokku panna kolm eraldi tööriista (FastAPI, SQLAlchemy, Alembic) ja
  seadistada need ise. Admin-paneeli, autentimist ega kasutajate haldust pole.
- SQLAlchemy õppimise lävi on kõrge, selles on kaks erinevat stiili (Core ja
  ORM) ning dokumentatsioon on mahukas.
- Alembic ei tuvasta kõiki muudatusi automaatselt, migratsioone tuleb
  rohkem käsitsi üle kontrollida.

### 3. Flask + Peewee

Flask on minimaalne raamistik, kus on ainult marsruudid (URL -> funktsioon).
Peewee on väike ja lihtne ORM, mille mudelid näevad välja sarnased Django
omadele.

**Plussid meie projekti jaoks**

- Väga väike ja kiire selgeks saada, sobib väikesele projektile.
- Peewee'l on tööriist `pwiz`, mis loeb olemasolevast andmebaasist mudelid
  sisse, nii et meie valmis SQL-ist saaks kohe koodi.
- Vähe "maagiat": on lihtne aru saada, mis päring andmebaasi läheb.

**Miinused**

- Peewee migratsioonid (`playhouse.migrate`) tuleb kirjutada käsitsi, ei ole
  automaatset `makemigrations` sarnast lahendust. Meie skeem muutub veel
  (näiteks istekohtade ajutine lukustamine broneerimise ajal), nii et see
  oleks palju lisatööd.
- Peewee kogukond on palju väiksem kui Djangol või SQLAlchemyl.
- Autentimise, valideerimise ja admin-paneeli peab ise juurde ehitama või
  eraldi lisadena otsima.

## Võrdlus

| | Django ORM | FastAPI + SQLAlchemy | Flask + Peewee |
| --- | --- | --- | --- |
| PostgreSQL / MariaDB | jah / jah | jah / jah | jah / jah |
| Olemasoleva DB sisselugemine | `inspectdb` | automap, `sqlacodegen` | `pwiz` |
| Migratsioonid | sisse ehitatud, automaatsed | Alembic, osaliselt automaatsed | käsitsi |
| Admin ja autentimine | olemas | pole | pole |
| Õppimise lävi | keskmine | kõrge | madal |
| Kogukond ja dokumentatsioon | väga suur | suur | väike |

## Valik: Django + Django ORM

Valisime Django, sest meie projektis on palju omavahel seotud tabeleid (kinod,
saalid, kohad, seansid, broneeringud, maksed, uudised) ja skeem muutub veel.
Selle juures on kõige suurem abi automaatsetest migratsioonidest, mis on
Djangos sisse ehitatud. Peewee puhul peaksime neid käsitsi kirjutama ja
SQLAlchemy puhul seadistama eraldi tööriista.

Kuna SQL-skeem on enne valmis, on oluline, et ORM ei sunniks tabeleid ümber
nimetama. Djangos saame `inspectdb`-ga olemasolevast andmebaasist mudelid
sisse lugeda ning `db_table` ja `db_column` abil eestikeelsed tabelid ja
veerud alles jätta.

Kinoprojektis on vaja ka kasutajaid, sisselogimist ja võimalust filme,
seansse ja uudiseid lisada. Django annab need kohe kaasa (admin-paneel,
autentimine). FastAPI oleks puhta API jaoks kergem ja kiirem, aga selle
suurusega projekti juures ei ole kiirus probleem ja puuduvate osade ise
ehitamine võtaks rohkem aega kui Django õppimine.
