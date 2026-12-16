<!--
  Üks film filmide nimekirjas. Vanem (FilmsView) annab filmi propsina,
  kaart ainult näitab seda ega muuda midagi.
-->
<script setup>
import { formatDate, isComingSoon, year } from '../format.js'
import FilmPoster from './FilmPoster.vue'

defineProps({
  // Kuju tuleb failist cinema/serializers.py (MovieListSerializer)
  film: { type: Object, required: true },
  // Väike kaart reas "Varsti kinos": ilma žanrite ja aastata
  compact: { type: Boolean, default: false },
})
</script>

<template>
  <article class="film-card">
    <RouterLink :to="{ name: 'film', params: { id: film.id } }">
      <FilmPoster :title="film.title" :url="film.poster_url" />
      <h3>{{ film.title }}</h3>
    </RouterLink>
    <template v-if="!compact">
      <p class="muted small">{{ film.genres.map((genre) => genre.name).join(', ') }}</p>
      <p class="muted small">{{ year(film.release_date) }}</p>
    </template>
    <p v-if="isComingSoon(film.release_date)" class="small"><strong>Alates {{ formatDate(film.release_date) }}</strong></p>
  </article>
</template>
