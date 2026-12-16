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
| Arendusandmed | `manage.py seed_dev_data` |
| Testid | mudelite piirangud, API, arendusandmete käsk |
| Docker | `docker compose`: db, backend, frontend |

## Teadlikult tegemata

| Funktsioon | Praegune seis | Jira |
| --- | --- | --- |
| Filmide otsing pealkirja ja kino järgi | pole | |
| Piletite broneerimine | kohti saab kaardil valida, broneerimise API ja "Minu broneeringud" puuduvad | |
| Maksed | tabel `maksed` on olemas | |
| Filmiplakatid | väli `plakati_url` on olemas, arendusandmetes plakateid pole (näidatakse halli kasti) | |

## Kust edasi minna

| Funktsioon | Mudelid | Mida muuta |
| --- | --- | --- |
| Broneerimine | `Booking`, `BookedSeat` | uus API, nupp "Broneeri" lehel `SeatMapView.vue`, leht "Minu broneeringud" |
| Maksmine | `Payment` | vajab broneerimist ja makseteenuse valikut |

## Sõltuvused

```
Broneerimine ──> Maksmine
```

## Soovitatud järjekord

1. **Broneerimine** – kasutada `transaction.atomic`, et kaks inimest ei saaks
   sama kohta (andmebaasi piirang `unique_booked_seat_per_screening` on olemas).
2. **Maksed**.

Tööjaotus on failis [TEAM_WORK_PLAN.md](TEAM_WORK_PLAN.md).
