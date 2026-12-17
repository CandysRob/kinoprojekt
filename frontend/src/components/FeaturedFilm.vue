<!-- Esiletõstetud film avalehe ülaosas. Kirjeldust filmide nimekirjas pole, seega küsime filmi eraldi. -->
<script setup>
import { ref, watch } from 'vue'

import { fetchMovie } from '../api.js'
import FilmPoster from './FilmPoster.vue'

const props = defineProps({
  film: { type: Object, required: true },
})

const description = ref('')

watch(
  () => props.film.id,
  async (id) => {
    description.value = ''
    try {
      const movie = await fetchMovie(id)
      if (id === props.film.id) description.value = movie.description || ''
    } catch {
      // Ilma kirjelduseta on plokk ikka kasutatav
    }
  },
  { immediate: true },
)
</script>

<template>
  <section class="featured" aria-labelledby="featured-title">
    <div class="featured-inner">
      <RouterLink :to="{ name: 'film', params: { id: film.id } }" class="featured-poster" tabindex="-1" aria-hidden="true">
        <FilmPoster :title="film.title" :url="film.poster_url" />
      </RouterLink>
      <div>
        <h1 id="featured-title">{{ film.title }}</h1>
        <p class="featured-facts">
          {{ [film.genres.map((genre) => genre.name).join(', '), `${film.duration_minutes} min`, film.age_rating].filter(Boolean).join(' · ') }}
        </p>
        <p class="featured-text">{{ description }}</p>
        <RouterLink :to="{ name: 'film', params: { id: film.id } }" class="button primary">Vali seanss</RouterLink>
      </div>
    </div>
  </section>
</template>
