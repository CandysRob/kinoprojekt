<!-- Kinode leht (/kinod): iga kino aadress ja saalid. Andmed tulevad GET /api/cinemas/ kaudu. -->
<script setup>
import { onMounted, ref } from 'vue'

import { fetchCinemas } from '../api.js'
import AsyncState from '../components/AsyncState.vue'

const cinemas = ref([])
const loading = ref(true)
const error = ref('')

async function load() {
  loading.value = true
  error.value = ''
  try {
    cinemas.value = await fetchCinemas()
  } catch (err) {
    error.value = err.message
  } finally {
    loading.value = false
  }
}

onMounted(load)
</script>

<template>
  <h1>Kinod</h1>

  <AsyncState :loading="loading" :error="error" :empty="cinemas.length === 0" empty-text="Kinosid veel pole." @retry="load">
    <section v-for="cinema in cinemas" :key="cinema.id">
      <h2>{{ cinema.name }}</h2>
      <p class="muted">{{ cinema.street_address }}, {{ cinema.postal_code }} {{ cinema.city }}, {{ cinema.country }}</p>
      <p v-if="cinema.halls.length === 0" class="muted">Saale pole veel lisatud.</p>
      <table v-else class="table">
        <thead>
          <tr>
            <th>Saal</th>
            <th>Ekraan</th>
            <th>Kohti</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="hall in cinema.halls" :key="hall.id">
            <td>{{ hall.name }}</td>
            <td>{{ hall.screen_type }}</td>
            <td>{{ hall.capacity }}</td>
          </tr>
        </tbody>
      </table>
    </section>
  </AsyncState>
</template>
