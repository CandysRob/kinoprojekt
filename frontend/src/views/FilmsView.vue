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

  Otsing: päring läheb teele siis, kui kasutaja pole 300 ms midagi kirjutanud,
  muidu tuleks iga tähe kohta eraldi päring.
-->
<script setup>
import { computed, onMounted, onUnmounted, ref, watch } from 'vue'

import { fetchCinemas, fetchGenres, fetchMovies } from '../api.js'
import AsyncState from '../components/AsyncState.vue'
import FilmCard from '../components/FilmCard.vue'
import { formatDate } from '../format.js'

// ref() teeb väärtuse reaktiivseks: kui seda muuta, uueneb ka leht
const films = ref([])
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
// Otsinguväljale kirjutatud tekst
const searchText = ref('')

const hasFilters = computed(() => Boolean(searchText.value || selectedGenre.value || selectedCinema.value || selectedDate.value))

const emptyText = computed(() => {
  if (searchText.value.trim() || selectedGenre.value || selectedCinema.value) {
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
      search: searchText.value.trim(),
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

let searchTimer
watch(searchText, () => {
  clearTimeout(searchTimer)
  searchTimer = setTimeout(load, 300)
})
onUnmounted(() => clearTimeout(searchTimer))

function showAll() {
  searchText.value = ''
  selectedCinema.value = ''
  selectedDate.value = ''
  selectedGenre.value = ''
}
</script>

<template>
  <h1>Filmid</h1>

  <div class="filters" role="search">
    <label for="search">Otsi filmi</label>
    <input id="search" v-model="searchText" type="search" placeholder="Pealkiri" autocomplete="off" />
    <label for="genre">Žanr</label>
    <select id="genre" v-model="selectedGenre">
      <option value="">Kõik žanrid</option>
      <option v-for="genre in genres" :key="genre.id" :value="genre.id">{{ genre.name }}</option>
    </select>
    <label for="cinema">Kino</label>
    <select id="cinema" v-model="selectedCinema">
      <option value="">Kõik kinod</option>
      <option v-for="cinema in cinemas" :key="cinema.id" :value="cinema.id">{{ cinema.name }}</option>
    </select>
    <label for="screening-date">Seansi kuupäev</label>
    <input id="screening-date" v-model="selectedDate" type="date" />
    <button v-if="hasFilters" type="button" class="button" @click="showAll">Näita kõiki filme</button>
  </div>
  <p v-if="selectedDate" class="muted">Filmid, mille seanss on {{ formatDate(selectedDate) }}</p>

  <AsyncState
    :loading="loading"
    :error="error"
    :empty="films.length === 0"
    :empty-text="emptyText"
    @retry="load"
  >
    <div class="film-grid">
      <FilmCard v-for="film in films" :key="film.id" :film="film" />
    </div>
  </AsyncState>
</template>
