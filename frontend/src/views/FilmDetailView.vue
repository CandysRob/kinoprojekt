<!--
  Filmi leht (/filmid/:id). Ruuter annab aadressist :id propsina (router.js).
  Leht laeb kolm asja: filmi andmed, selle filmi tulevased seansid ja arvustused.
-->
<script setup>
import { computed, ref, watch } from 'vue'

import { fetchMovie, fetchReviews, fetchScreenings } from '../api.js'
import AsyncState from '../components/AsyncState.vue'
import FilmPoster from '../components/FilmPoster.vue'
import ReviewForm from '../components/ReviewForm.vue'
import TimeLink from '../components/TimeLink.vue'
import { formatDate, formatDay, formatLanguages, formatRating, groupBy, isComingSoon, year } from '../format.js'

const props = defineProps({
  id: { type: String, required: true },
})

const film = ref(null)
const screenings = ref([])
const reviews = ref([])
const loading = ref(true)
const error = ref('')

// "Põnevus, Ulme · 2026 · 131 min · K-12". Puuduv väli jääb koos punktiga välja.
const filmFacts = computed(() => {
  const { genres, release_date, duration_minutes, age_rating } = film.value
  const duration = duration_minutes && `${duration_minutes} min`
  return [genres.map((genre) => genre.name).join(', '), year(release_date), duration, age_rating].filter(Boolean).join(' · ')
})

// Seansid päevade kaupa ja päeva sees kinode kaupa
const days = computed(() =>
  groupBy(screenings.value, (screening) => formatDay(screening.starts_at)).map((day) => ({
    ...day,
    cinemas: groupBy(day.items, (screening) => screening.cinema.name),
  })),
)
// Alguses näitame kolme päeva, et arvustused ei jääks liiga alla
const showAllDays = ref(false)
const visibleDays = computed(() => (showAllDays.value ? days.value : days.value.slice(0, 3)))

async function load() {
  showAllDays.value = false
  loading.value = true
  error.value = ''
  try {
    // Promise.all teeb päringud korraga ja ootab, kuni kõik on valmis
    const [movie, movieScreenings, movieReviews] = await Promise.all([
      fetchMovie(props.id),
      fetchScreenings(props.id),
      fetchReviews(props.id),
    ])
    film.value = movie
    screenings.value = movieScreenings
    reviews.value = movieReviews
  } catch (err) {
    film.value = null
    error.value = err.status === 404 ? 'Sellist filmi ei leitud.' : err.message
  } finally {
    loading.value = false
  }
}

// Pärast arvustuse lisamist uuendame ainult keskmist hinnet ja arvustusi
async function reloadReviews() {
  const [movie, movieReviews] = await Promise.all([fetchMovie(props.id), fetchReviews(props.id)])
  film.value = movie
  reviews.value = movieReviews
}

// immediate: true laeb kohe ja uuesti, kui aadressis olev id muutub
watch(() => props.id, load, { immediate: true })
</script>

<template>
  <p><RouterLink to="/">← Kõik filmid</RouterLink></p>
  <AsyncState :loading="loading" :error="error" @retry="load">
    <article v-if="film" class="film-detail">
      <FilmPoster :title="film.title" :url="film.poster_url" />
      <div>
        <h1>{{ film.title }}</h1>
        <p v-if="isComingSoon(film.release_date)"><strong>Varsti kinos</strong></p>
        <p class="muted">{{ filmFacts }}</p>
        <p>{{ film.description || 'Kirjeldus puudub.' }}</p>
        <p v-if="film.trailer_url">
          <a :href="film.trailer_url" class="button" target="_blank" rel="noopener noreferrer">Vaata treilerit</a>
        </p>

        <h2>Seansid</h2>
        <p v-if="screenings.length === 0" class="muted">Sellel filmil pole praegu seansse.</p>
        <template v-else>
          <p class="muted">{{ formatLanguages(screenings) }}</p>
          <section v-for="day in visibleDays" :key="day.key" class="day">
            <h3>{{ day.key }}</h3>
            <div v-for="cinema in day.cinemas" :key="cinema.key" class="day-cinema">
              <p>{{ cinema.key }}</p>
              <div class="times">
                <TimeLink v-for="screening in cinema.items" :key="screening.id" :screening="screening" />
              </div>
            </div>
          </section>
          <button v-if="days.length > visibleDays.length" type="button" class="button" @click="showAllDays = true">
            Näita kõiki päevi ({{ days.length }})
          </button>
        </template>
        <p v-if="screenings.length > 0" class="muted small">Vabade kohtade nägemiseks vali kellaaeg.</p>

        <h2>Arvustused</h2>
        <p v-if="film.average_rating !== null">
          Keskmine hinne: <strong>{{ formatRating(film.average_rating) }}</strong> / 5
        </p>
        <!-- key: teise filmi lehel alustab vorm tühjalt -->
        <ReviewForm :key="film.id" :movie-id="film.id" @saved="reloadReviews" />
        <p v-if="reviews.length === 0" class="muted">Arvustusi veel pole.</p>
        <div v-for="review in reviews" :key="review.id" class="review">
          <p><strong>{{ '★'.repeat(review.rating) }}{{ '☆'.repeat(5 - review.rating) }}</strong> {{ review.author }}</p>
          <p v-if="review.comment">{{ review.comment }}</p>
          <p class="muted small">{{ formatDate(review.created_at) }}</p>
        </div>
      </div>
    </article>
  </AsyncState>
</template>
