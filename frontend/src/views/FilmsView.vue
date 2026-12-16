<!--
  Avaleht (/): kõik filmid.

  Kuidas filmid ekraanile jõuavad:
    1. onMounted käivitab load() kohe, kui leht on ekraanil.
    2. fetchMovies() teeb päringu GET /api/movies/ (src/api.js).
    3. Vite suunab päringu Djangole -> MovieViewSet (cinema/api_views.py)
       -> ORM päring PostgreSQL-i tabelisse "filmid" -> JSON.
    4. films.value = [...] ja Vue joonistab kaardid uuesti.

  Filtrid: kui kasutaja valib kuupäeva või žanri, käivitab watch() uuesti load()
  ja päring on GET /api/movies/?date=2026-11-28&genre=3. Filtreerib backend, mitte Vue.
-->
<script setup>
import { computed, onMounted, ref, watch } from 'vue'

import { fetchGenres, fetchMovies } from '../api.js'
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

const emptyText = computed(() => {
  if (selectedGenre.value) return 'Selliseid filme ei leitud. Vali teine žanr või kuupäev.'
  if (selectedDate.value) return `${formatDate(selectedDate.value)} seansse pole. Vali teine kuupäev.`
  return 'Filme veel pole. Käivita arendusandmete käsk seed_dev_data.'
})

async function load() {
  loading.value = true
  error.value = ''
  try {
    // Žanrid laeme ainult esimesel korral
    if (genres.value.length === 0) genres.value = await fetchGenres()
    films.value = await fetchMovies(selectedDate.value, selectedGenre.value)
  } catch (err) {
    error.value = err.message
  } finally {
    loading.value = false
  }
}

onMounted(load)
// Filtri muutmisel (ka tühjendamisel) laeme filmid uuesti
watch([selectedDate, selectedGenre], load)

function showAll() {
  selectedDate.value = ''
  selectedGenre.value = ''
}
</script>

<template>
  <h1>Filmid</h1>

  <div class="filters">
    <label for="genre">Žanr</label>
    <select id="genre" v-model="selectedGenre">
      <option value="">Kõik žanrid</option>
      <option v-for="genre in genres" :key="genre.id" :value="genre.id">{{ genre.name }}</option>
    </select>
    <label for="screening-date">Seansi kuupäev</label>
    <input id="screening-date" v-model="selectedDate" type="date" />
    <button v-if="selectedDate || selectedGenre" type="button" class="button" @click="showAll">Näita kõiki filme</button>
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
