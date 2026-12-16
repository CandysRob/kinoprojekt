<!--
  Seansi istekohtade kaart (/seansid/:id), SRS FR-4.1 – 4.3 ja 6.1 – 6.4.

  4.1 Saali kõik kohad ridade kaupa, rea sees numbri järgi (järjestab backend).
  4.2 Juba broneeritud kohad on maha võetud ja neid ei saa valida.
  4.3 Valida saab 1–10 vaba kohta. 11. koha valimisel tuleb teade ja kohta ei lisata.
      Kokkuvõttes on jooksev summa: kohtade arv × seansi alghind.

  Kohad on nupud, seega töötavad ka klaviatuuriga (Tab, Enter, tühik). Koha olek
  ei ole ainult värvis: broneeritud kohal on "×" ja triibud, valitud kohal "✓"
  ning ekraanilugeja kuuleb olekut aria-label'ist (NFR-U4).

  6.1 "Broneeri" saadab valitud kohad backendile ja avab broneeringu lehe, kus saab maksta.
  6.2 Külastaja läheb enne sisselogimise lehele ja tuleb siia tagasi. Valik on
      aadressis (?kohad=12,13), et see sisselogimise ajal kaduma ei läheks.
  6.3 Kui keegi jõudis koha enne ära võtta, tuleb teade ja kaart laetakse uuesti.
      Valikusse jäävad need kohad, mis on ikka vabad.
-->
<script setup>
import { computed, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'

import { fetchScreening, fetchSeatMap, postBooking } from '../api.js'
import { currentUser, loadUser, userError } from '../auth.js'
import AsyncState from '../components/AsyncState.vue'
import { formatDate, formatPrice, formatTime } from '../format.js'

const props = defineProps({
  id: { type: String, required: true },
})

const route = useRoute()
const router = useRouter()

const screening = ref(null)
const rows = ref([])
const maxSeats = ref(10)
const loading = ref(true)
const error = ref('')
// Valitud kohtade id-d valimise järjekorras
const selectedIds = ref([])
// Teade, kui kasutaja proovib valida rohkem kui maxSeats kohta
const limitMessage = ref('')
// Teade, kui broneerimine ebaõnnestus
const bookingError = ref('')
const sending = ref(false)

// keepIds: kohad, mis jäävad valituks, kui need on ikka vabad
async function load(keepIds = []) {
  loading.value = true
  error.value = ''
  selectedIds.value = []
  limitMessage.value = ''
  try {
    const [screeningData, seatMap] = await Promise.all([fetchScreening(props.id), fetchSeatMap(props.id)])
    screening.value = screeningData
    rows.value = seatMap.rows
    maxSeats.value = seatMap.max_seats
    if (!hasStarted.value) {
      const freeIds = seatMap.rows.flatMap((row) => row.seats.filter((seat) => !seat.taken).map((seat) => seat.id))
      selectedIds.value = freeIds.filter((id) => keepIds.includes(id)).slice(0, seatMap.max_seats)
    }
  } catch (err) {
    screening.value = null
    error.value = err.status === 404 ? 'Sellist seanssi ei leitud.' : err.message
  } finally {
    loading.value = false
  }
}

// Alanud seansile kohti valida ei saa (broneerida ka mitte, FR-6.4)
const hasStarted = computed(() => screening.value && new Date(screening.value.starts_at) <= new Date())

function openScreening() {
  bookingError.value = ''
  // "?kohad=12,13" -> [12, 13], kui kasutaja tuli tagasi sisselogimise lehelt
  return load(String(route.query.kohad || '').split(',').map(Number))
}

watch(() => props.id, openScreening, { immediate: true })

const isSelected = (seat) => selectedIds.value.includes(seat.id)

function toggle(seat) {
  if (seat.taken || hasStarted.value || sending.value) return
  bookingError.value = ''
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
  bookingError.value = ''
}

function goToLogin() {
  const next = router.resolve({ path: route.path, query: { kohad: selectedIds.value.join(',') } }).fullPath
  return router.push({ name: 'login', query: { next } })
}

async function book() {
  sending.value = true
  bookingError.value = ''
  try {
    // Küsime backendilt, sest seanss võis vahepeal aeguda või kasutaja teises aknas välja logida
    await loadUser()
    if (userError.value) throw new Error(userError.value)
    if (!currentUser.value) return await goToLogin()
    const booking = await postBooking(screening.value.id, selectedIds.value)
    await router.push({ name: 'booking', params: { id: booking.id } })
  } catch (err) {
    // 400: { screening: ["See seanss on juba alanud..."] }
    bookingError.value = err.fields ? Object.values(err.fields).flat().join(' ') : err.message
    if (err.status === 409) await load(selectedIds.value)
  } finally {
    sending.value = false
  }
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

  <AsyncState :loading="loading" :error="error" @retry="openScreening">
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
            <p v-if="bookingError" class="limit-message" role="alert">{{ bookingError }}</p>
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
            <button type="button" class="button primary" :disabled="selectedIds.length === 0 || sending" @click="book">Broneeri</button>
            <button v-if="selectedIds.length > 0" type="button" class="button" :disabled="sending" @click="clearSelection">Tühjenda valik</button>
          </div>
          <p v-if="!currentUser" class="muted small">Broneerimiseks pead sisse logima. Sinu valik jääb alles.</p>
        </section>
      </template>
    </template>
  </AsyncState>
</template>
