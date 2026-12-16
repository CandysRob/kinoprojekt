<!-- Minu broneeringud (/minu-broneeringud): kasutaja enda broneeringud, uusimad ees (järjestab backend). -->
<script setup>
import { onMounted, ref } from 'vue'

import { fetchBookings } from '../api.js'
import AsyncState from '../components/AsyncState.vue'
import BookingInfo from '../components/BookingInfo.vue'
import { canPay } from '../format.js'

const bookings = ref([])
const loading = ref(true)
const error = ref('')

async function load() {
  loading.value = true
  error.value = ''
  try {
    bookings.value = await fetchBookings()
  } catch (err) {
    error.value = err.message
  } finally {
    loading.value = false
  }
}

onMounted(load)
</script>

<template>
  <h1>Minu broneeringud</h1>
  <AsyncState
    :loading="loading"
    :error="error"
    :empty="bookings.length === 0"
    empty-text="Sul pole veel ühtegi broneeringut."
    @retry="load"
  >
    <article v-for="booking in bookings" :key="booking.id" class="booking">
      <h2>{{ booking.screening.movie.title }}</h2>
      <BookingInfo :booking="booking" />
      <p>
        <RouterLink :to="{ name: 'booking', params: { id: booking.id } }">
          {{ canPay(booking) ? 'Maksa' : 'Vaata broneeringut' }}<span class="visually-hidden">: {{ booking.screening.movie.title }}, broneering nr {{ booking.id }}</span>
        </RouterLink>
      </p>
    </article>
  </AsyncState>
</template>
