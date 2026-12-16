# Kinoprojekti teekaart

Seis: detsember 2026.

> **Jira:** repos ei ole Jira ülesannete numbreid ega pealkirju. Allpool on
> funktsioonid nimetatud sisu järgi ja veerg "Jira" on tühi. Lisage sinna oma
> ülesannete numbrid. Aktsepteerimistingimused on Jiras, mitte siin.

## Mis praegu töötab

| Osa | Sisu |
| --- | --- |
| Andmebaas | PostgreSQL 16, 13 tabelit `project.sql` järgi, Django migratsioonid |
| Mudelid | `cinema/models.py` (kasutajad, kinod, saalid, kohad, filmid, žanrid, seansid, broneeringud, maksed, arvustused, uudised) |
| Admin-paneel | kõigi tabelite lisamine ja muutmine (`/admin/`) |
| API | filmid, žanrid, kinod, seansid, istekohtade kaart, uudised, arvustused (`/api/`) |
| Lehed | filmid, filmi leht koos seansside ja arvustustega, seansid, istekohtade kaart, kinod, uudised |
| Filtrid | filmid žanri ja kuupäeva järgi, seansid kuupäeva järgi |
| Kasutaja konto | registreerumine, sisse- ja väljalogimine, oma andmete muutmine (`/api/auth/`, `/konto`) |
| Arvustused | sisselogitud kasutaja hindab filmi ühe korra, filmi lehel on keskmine hinne |
| Piletite broneerimine | kohakaardilt 1–10 kohta, topeltbroneeringu viga, leht "Minu broneeringud" (`/api/bookings/`) |
| Maksed | testmakse: õnnestumine, ebaõnnestumine, uuesti proovimine |
| Arendusandmed | `manage.py seed_dev_data` |
| Testid | mudelite piirangud, API, arendusandmete käsk |
| Docker | `docker compose`: db, backend, frontend |

## Teadlikult tegemata

| Funktsioon | Praegune seis | Jira |
| --- | --- | --- |
| Filmide otsing pealkirja ja kino järgi | pole | |
| Päris makseteenus | kasutusel on testmakse (`cinema/payment_provider.py`) | |
| Maksmata broneeringu aegumine ja tühistamine | pole, kohad jäävad kinni | |
| Filmiplakatid | väli `plakati_url` on olemas, arendusandmetes plakateid pole (näidatakse halli kasti) | |

## Kust edasi minna

| Funktsioon | Mudelid | Mida muuta |
| --- | --- | --- |
| Aegumine ja tühistamine | `Booking`, `BookedSeat` | `cinema/booking_views.py`, kohtade vabastamine |
| Päris makseteenus | `Payment` | `cinema/payment_provider.py` ja `pay_booking` |

## Sõltuvused

```
Broneerimine ──> Maksmine
```

## Soovitatud järjekord

1. **Maksmata broneeringu aegumine ja tühistamine** – muidu jäävad maksmata
   kohad igaveseks kinni.
2. **Päris makseteenus** testmakse asemele.

Tööjaotus on failis [TEAM_WORK_PLAN.md](TEAM_WORK_PLAN.md).
