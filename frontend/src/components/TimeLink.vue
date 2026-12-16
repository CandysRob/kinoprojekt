<!-- Ühe seansi kellaaeg nupuna. Vajutamisel avaneb kohakaart. -->
<script setup>
import { formatPrice, formatTime } from '../format.js'

defineProps({
  screening: { type: Object, required: true },
})
</script>

<template>
  <RouterLink :to="{ name: 'screening', params: { id: screening.id } }" class="time-link">
    <strong>{{ formatTime(screening.starts_at) }}</strong>
    <span>{{ screening.hall.name }}</span>
    <span>{{ formatPrice(screening.base_price) }}</span>
  </RouterLink>
</template>
