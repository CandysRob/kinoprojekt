"""
Vahemälu tühistamine.

API nimekirjad on vahemälus (api_views.CachedListMixin). Kui filmi, žanri,
kino, saali või seanssi lisatakse, muudetakse või kustutatakse (näiteks
admin-paneelis või käsuga seed_dev_data), tühjendatakse vahemälu ja järgmine
päring loeb värsked andmed andmebaasist. Sama kehtib uudiste kohta.

Arvustusi lisatakse palju sagedamini (iga kasutaja võib kirjutada), seega
nende muutmisel kustutatakse ainult selle filmi arvustuste kirje.
"""

from django.core.cache import cache
from django.db.models.signals import m2m_changed, post_delete, post_save

from .api_views import review_cache_key
from .models import Cinema, Genre, Hall, Movie, MovieGenre, News, Review, Screening

CACHED_MODELS = [Movie, Genre, MovieGenre, Cinema, Hall, Screening, News]


def clear_api_cache(sender, **kwargs):
    # Neid andmeid muudetakse harva, seega on lihtsam tühjendada kogu vahemälu
    # kui otsida üles kõik võtmed, kus muudetud rida võib olla (nt iga filmi seansid)
    cache.clear()


for model in CACHED_MODELS:
    post_save.connect(clear_api_cache, sender=model)
    post_delete.connect(clear_api_cache, sender=model)

# movie.genres.add(...) ja .remove(...) ei saada post_save signaali
m2m_changed.connect(clear_api_cache, sender=MovieGenre)


def clear_review_cache(sender, instance, **kwargs):
    cache.delete(review_cache_key(instance.movie_id))


post_save.connect(clear_review_cache, sender=Review)
post_delete.connect(clear_review_cache, sender=Review)
