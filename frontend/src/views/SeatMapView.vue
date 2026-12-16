<!--
  Seansi istekohtade kaart (/seansid/:id), SRS FR-4.1 – 4.3.

  4.1 Saali kõik kohad ridade kaupa, rea sees numbri järgi (järjestab backend).
  4.2 Juba broneeritud kohad on maha võetud ja neid ei saa valida.
  4.3 Valida saab 1–10 vaba kohta. 11. koha valimisel tuleb teade ja kohta ei lisata.
      Kokkuvõttes on jooksev summa: kohtade arv × seansi alghind.

  Kohad on nupud, seega töötavad ka klaviatuuriga (Tab, Enter, tühik). Koha olek
  ei ole ainult värvis: broneeritud kohal on "×" ja triibud, valitud kohal "✓"
  ning ekraanilugeja kuuleb olekut aria-label'ist (NFR-U4).

  Valik on ainult brauseris. Broneerimine (FR-6) tuleb koos kasutaja kontoga.
-->
<script setup>
import { computed, ref, watch } from 'vue'

import { fetchScreening, fetchSeatMap } from '../api.js'
import AsyncState from '../components/AsyncState.vue'
import { formatDate, formatPrice, formatTime } from '../format.js'

const props = defineProps({
  id: { type: String, required: true },
})

const screening = ref(null)
const rows = ref([])
const maxSeats = ref(10)
const loading = ref(true)
const error = ref('')
// Valitud kohtade id-d valimise järjekorras
const selectedIds = ref([])
// Teade, kui kasutaja proovib valida rohkem kui maxSeats kohta
const limitMessage = ref('')

async function load() {
  loading.value = true
  error.value = ''
  selectedIds.value = []
  limitMessage.value = ''
  try {
    const [screeningData, seatMap] = await Promise.all([fetchScreening(props.id), fetchSeatMap(props.id)])
    screening.value = screeningData
    rows.value = seatMap.rows
    maxSeats.value = seatMap.max_seats
  } catch (err) {
    screening.value = null
    error.value = err.status === 404 ? 'Sellist seanssi ei leitud.' : err.message
  } finally {
    loading.value = false
  }
}

watch(() => props.id, load, { immediate: true })

// Alanud seansile kohti valida ei saa (broneerida ka mitte, FR-6.4)
const hasStarted = computed(() => screening.value && new Date(screening.value.starts_at) <= new Date())

const isSelected = (seat) => selectedIds.value.includes(seat.id)

function toggle(seat) {
  if (seat.taken || hasStarted.value) return
  if (isSelected(seat)) {
    selectedIds.value = selectedIds.value.filter((id) => id !== seat.id)
    limitMessage.value = ''
  } else if (selectedIds.value.length >= maxSeats.value) {
    limitMessage.value = `Korraga saab valida kuni ${maxSeats.value} kohta.`
  } else {
    selectedIds.value = [...selectedIds.value, seat.id]
    limitMessage.value = ''
  }
}

function clearSelection() {
  selectedIds.value = []
  limitMessage.value = ''
}

// Valitud kohad kaardi järjekorras, nt ["A3", "A4", "C1"]
const selectedLabels = computed(() =>
  rows.value.flatMap((row) => row.seats.filter(isSelected).map((seat) => `${row.row}${seat.number}`)),
)

const freeCount = computed(() => rows.value.reduce((sum, row) => sum + row.seats.filter((s) => !s.taken).length, 0))

// Arvutame sentides, et vältida ujukomavigu (nt 3 × 8.10)
const total = computed(() => {
  if (!screening.value) return 0
  return (Math.round(Number(screening.value.base_price) * 100) * selectedIds.value.length) / 100
})

function seatLabel(row, seat) {
  const state = seat.taken ? 'broneeritud' : isSelected(seat) ? 'valitud' : 'vaba'
  return `Rida ${row.row}, koht ${seat.number}, ${state}`
}
</script>

<template>
  <p>
    <RouterLink v-if="screening" :to="{ name: 'film', params: { id: screening.movie.id } }">← {{ screening.movie.title }}</RouterLink>
    <RouterLink v-else to="/seansid">← Kõik seansid</RouterLink>
  </p>

  <AsyncState :loading="loading" :error="error" @retry="load">
    <template v-if="screening">
      <h1>{{ screening.movie.title }}</h1>
      <p class="muted">
        {{ formatDate(screening.starts_at) }} kell {{ formatTime(screening.starts_at) }}
        · {{ screening.cinema.name }}, {{ screening.hall.name }} ({{ screening.hall.screen_type }})
        · {{ formatPrice(screening.base_price) }} koht
      </p>

      <p v-if="hasStarted" class="state error" role="status">See seanss on juba alanud, kohti valida ei saa.</p>
      <p v-else-if="rows.length > 0" class="muted small">
        Vabu kohti {{ freeCount }}. Vali 1–{{ maxSeats }} kohta.
      </p>

      <p v-if="rows.length === 0" class="state">Selle saali kohti pole veel sisestatud.</p>
      <template v-else>
        <div class="seat-map-scroll">
          <div class="seat-map">
            <div class="screen" aria-hidden="true">Ekraan</div>
            <div v-for="row in rows" :key="row.row" class="seat-row" role="group" :aria-label="`Rida ${row.row}`">
              <span class="row-label" aria-hidden="true">{{ row.row }}</span>
              <button
                v-for="seat in row.seats"
                :key="seat.id"
                type="button"
                class="seat"
                :class="{ taken: seat.taken, selected: isSelected(seat) }"
                :disabled="seat.taken || hasStarted"
                :aria-pressed="isSelected(seat)"
                :aria-label="seatLabel(row, seat)"
                :title="seatLabel(row, seat)"
                @click="toggle(seat)"
              >
                <span aria-hidden="true">{{ seat.taken ? '×' : isSelected(seat) ? '✓' : seat.number }}</span>
              </button>
              <span class="row-label" aria-hidden="true">{{ row.row }}</span>
            </div>
          </div>
        </div>

        <ul class="seat-legend" aria-label="Tähised">
          <li><span class="seat" aria-hidden="true">1</span> vaba</li>
          <li><span class="seat selected" aria-hidden="true">✓</span> valitud</li>
          <li><span class="seat taken" aria-hidden="true">×</span> broneeritud</li>
        </ul>

        <section class="seat-summary" aria-labelledby="summary-title">
          <h2 id="summary-title">Sinu valik</h2>
          <!-- aria-live: ekraanilugeja ütleb muutuse ette ka siis, kui fookus on kaardil -->
          <div aria-live="polite">
            <p v-if="limitMessage" class="limit-message" role="alert">{{ limitMessage }}</p>
            <p v-if="selectedIds.length === 0" class="muted">Kohti pole valitud.</p>
            <template v-else>
              <p>Kohad: <strong>{{ selectedLabels.join(', ') }}</strong></p>
              <p>
                {{ selectedIds.length }} × {{ formatPrice(screening.base_price) }} =
                <strong class="seat-total">{{ formatPrice(total) }}</strong>
              </p>
            </template>
          </div>
          <div class="seat-actions">
            <button type="button" class="button" disabled title="Broneerimine pole veel valmis">Broneeri</button>
            <button v-if="selectedIds.length > 0" type="button" class="button" @click="clearSelection">Tühjenda valik</button>
          </div>
          <p class="muted small">Broneerimine tuleb koos kasutaja kontoga.</p>
        </section>
      </template>
    </template>
  </AsyncState>
</template>
