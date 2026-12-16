<!--
  Avaleht (/): kõik filmid.

  Kuidas filmid ekraanile jõuavad:
    1. onMounted käivitab load() kohe, kui leht on ekraanil.
    2. fetchMovies() teeb päringu GET /api/movies/ (src/api.js).
    3. Vite suunab päringu Djangole -> MovieViewSet (cinema/api_views.py)
       -> ORM päring PostgreSQL-i tabelisse "filmid" -> JSON.
    4. films.value = [...] ja Vue joonistab kaardid uuesti.

  Filtrid: kui kasutaja valib žanri, kino või kuupäeva, käivitab watch() uuesti load()
  ja päring on näiteks GET /api/movies/?genre=3&cinema=2. Filtreerib backend, mitte Vue.

  Otsing on päises (HeaderSearch.vue) ja tekst tuleb siia aadressist: /?otsing=täht.
-->
<script setup>
import { computed, onMounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'

import { fetchCinemas, fetchGenres, fetchMovies } from '../api.js'
import AsyncState from '../components/AsyncState.vue'
import ComingSoonRow from '../components/ComingSoonRow.vue'
import FeaturedFilm from '../components/FeaturedFilm.vue'
import FilmCard from '../components/FilmCard.vue'
import { formatDate, isComingSoon } from '../format.js'
import { searchFromRoute } from '../search.js'

const route = useRoute()
const router = useRouter()

// ref() teeb väärtuse reaktiivseks: kui seda muuta, uueneb ka leht
const films = ref([])
// Juba linastunud filmid ja eraldi all need, mis alles tulevad (varaseim ees)
const nowShowing = computed(() => films.value.filter((film) => !isComingSoon(film.release_date)))
const comingSoon = computed(() =>
  films.value
    .filter((film) => isComingSoon(film.release_date))
    .sort((a, b) => a.release_date.localeCompare(b.release_date)),
)
// Esiletõstetud film: uusim linastunud film, mille töötaja on admin-paneelis esile tõstnud
const featured = computed(() =>
  nowShowing.value
    .filter((film) => film.is_featured)
    .sort((a, b) => (b.release_date || '').localeCompare(a.release_date || ''))[0],
)
const loading = ref(true)
const error = ref('')
// Valitud kuupäev kujul "2026-11-28", tühi = kõik filmid
const selectedDate = ref('')
const genres = ref([])
// Valitud žanri id, tühi = kõik žanrid
const selectedGenre = ref('')
const cinemas = ref([])
// Valitud kino id, tühi = kõik kinod
const selectedCinema = ref('')
// Päises otsitud tekst
const searchText = computed(() => searchFromRoute(route))

const hasFilters = computed(() => Boolean(searchText.value || selectedGenre.value || selectedCinema.value || selectedDate.value))

const emptyText = computed(() => {
  if (comingSoon.value.length > 0) return 'Praegu kinos selliseid filme pole. Vaata rida „Varsti kinos”.'
  if (searchText.value || selectedGenre.value || selectedCinema.value) {
    return 'Selliseid filme ei leitud. Muuda otsingut või filtreid.'
  }
  if (selectedDate.value) return `${formatDate(selectedDate.value)} seansse pole. Vali teine kuupäev.`
  return 'Filme veel pole. Käivita arendusandmete käsk seed_dev_data.'
})

// Mitmes päring see on. Aeglane vana vastus ei tohi uue otsingu tulemust üle kirjutada.
let lastRequest = 0

async function load() {
  const requestNumber = ++lastRequest
  loading.value = true
  error.value = ''
  try {
    // Žanrid ja kinod laeme ainult esimesel korral
    if (genres.value.length === 0) genres.value = await fetchGenres()
    if (cinemas.value.length === 0) cinemas.value = await fetchCinemas()
    const found = await fetchMovies({
      search: searchText.value,
      genre: selectedGenre.value,
      cinema: selectedCinema.value,
      date: selectedDate.value,
    })
    if (requestNumber === lastRequest) films.value = found
  } catch (err) {
    if (requestNumber === lastRequest) error.value = err.message
  } finally {
    if (requestNumber === lastRequest) loading.value = false
  }
}

onMounted(load)
// Filtri muutmisel (ka tühjendamisel) laeme filmid uuesti
watch([selectedDate, selectedGenre, selectedCinema], load)
watch(searchText, () => {
  // Teisele lehele minnes kaob otsing samuti aadressist, siis pole filme enam vaja
  if (route.name === 'films') load()
})

function showAll() {
  if (searchText.value) router.replace({ name: 'films' })
  selectedCinema.value = ''
  selectedDate.value = ''
  selectedGenre.value = ''
}
</script>

<template>
  <FeaturedFilm v-if="!error && !hasFilters && featured" :film="featured" />

  <component :is="!hasFilters && featured ? 'h2' : 'h1'" class="list-title">Praegu kinos</component>

  <div class="filters">
    <select id="genre" aria-label="Žanr" v-model="selectedGenre">
      <option value="">Kõik žanrid</option>
      <option v-for="genre in genres" :key="genre.id" :value="genre.id">{{ genre.name }}</option>
    </select>
    <select id="cinema" aria-label="Kino" v-model="selectedCinema">
      <option value="">Kõik kinod</option>
      <option v-for="cinema in cinemas" :key="cinema.id" :value="cinema.id">{{ cinema.name }}</option>
    </select>
    <input id="screening-date" aria-label="Seansi kuupäev" title="Seansi kuupäev" v-model="selectedDate" type="date" />
    <button v-if="hasFilters" type="button" class="button" @click="showAll">Näita kõiki filme</button>
  </div>
  <p v-if="selectedDate" class="muted">Filmid, mille seanss on {{ formatDate(selectedDate) }}</p>

  <AsyncState
    :loading="loading"
    :error="error"
    :empty="nowShowing.length === 0"
    :empty-text="emptyText"
    @retry="load"
  >
    <div class="film-grid">
      <FilmCard v-for="film in nowShowing" :key="film.id" :film="film" />
    </div>
  </AsyncState>

  <ComingSoonRow v-if="!error && comingSoon.length > 0" :films="comingSoon" />
</template>
