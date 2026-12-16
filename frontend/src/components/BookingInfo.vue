<!-- Ühe broneeringu andmed: aeg, kino ja saal, kohad, summa ning olek (SRS FR-6.5). -->
<script setup>
import { formatDate, formatPrice, formatSeats, formatTime } from '../format.js'

defineProps({
  booking: { type: Object, required: true },
})
</script>

<template>
  <p>
    {{ formatDate(booking.screening.starts_at) }} kell {{ formatTime(booking.screening.starts_at) }}
    · {{ booking.screening.cinema.name }}, {{ booking.screening.hall.name }}
  </p>
  <p>Kohad: <strong>{{ formatSeats(booking.seats) }}</strong></p>
  <p>Summa: <strong>{{ formatPrice(booking.total) }}</strong> · Olek: <strong>{{ booking.status }}</strong></p>
  <p class="muted small">
    Broneering nr {{ booking.id }}, tehtud {{ formatDate(booking.created_at) }} kell {{ formatTime(booking.created_at) }}
  </p>
</template>
