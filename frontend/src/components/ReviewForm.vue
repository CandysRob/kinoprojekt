<!--
  Arvustuse lisamine filmi lehel. Külastaja näeb vormi asemel sisselogimise linki,
  mis toob ta pärast sisselogimist sama filmi juurde tagasi.
-->
<script setup>
import { reactive, ref } from 'vue'

import { postReview } from '../api.js'
import { currentUser } from '../auth.js'

const props = defineProps({
  movieId: { type: Number, required: true },
})
const emit = defineEmits(['saved'])

const form = reactive({ rating: '', comment: '' })
const errors = ref([])
const saved = ref(false)
const sending = ref(false)

async function submit() {
  sending.value = true
  errors.value = []
  try {
    await postReview({ movie: props.movieId, rating: form.rating, comment: form.comment })
    saved.value = true
    emit('saved')
  } catch (err) {
    // err.fields on nt { rating: ["Hinnang peab olema vahemikus 1–5."] }
    errors.value = err.fields ? Object.values(err.fields).flat() : [err.message]
  } finally {
    sending.value = false
  }
}
</script>

<template>
  <p v-if="saved" role="status">Aitäh! Sinu arvustus on lisatud.</p>
  <p v-else-if="!currentUser">
    <RouterLink :to="{ name: 'login', query: { next: $route.fullPath } }">Logi sisse</RouterLink>, et filmi arvustada.
  </p>
  <form v-else class="form" novalidate @submit.prevent="submit">
    <div v-if="errors.length > 0" role="alert">
      <p v-for="error in errors" :key="error" class="error-text">{{ error }}</p>
    </div>
    <div class="field">
      <label for="review-rating">Sinu hinne</label>
      <select id="review-rating" v-model="form.rating">
        <option value="" disabled>Vali hinne</option>
        <option v-for="rating in [5, 4, 3, 2, 1]" :key="rating" :value="rating">{{ rating }} / 5</option>
      </select>
    </div>
    <div class="field">
      <label for="review-comment">Kommentaar (valikuline)</label>
      <textarea id="review-comment" v-model="form.comment" rows="3"></textarea>
    </div>
    <button type="submit" class="button" :disabled="sending">Lisa arvustus</button>
  </form>
</template>
