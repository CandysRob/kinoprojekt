<!--
  Ühe broneeringu leht (/minu-broneeringud/:id), SRS FR-7.1 – 7.3.

  7.1 Ootel broneeringut saab siin maksta.
  7.2 Õnnestunud makse järel on olek "makstud" ja maksmise vorm kaob.
  7.3 Ebaõnnestunud või katkestatud makse järel jääb vorm alles ja saab uuesti proovida.

  Maksta saab 15 minutit (expires_at), siis broneering tühistatakse ja kohad vabanevad.
  Maksmata broneeringu saab ka ise tühistada.

  Makse on testmakse (cinema/payment_provider.py): kaardi andmeid ei küsita ja
  tulemuse valib kasutaja ise väljal "Testmakse tulemus".
-->
<script setup>
import { ref, watch } from 'vue'

import { fetchBooking, postCancelBooking, postPayment } from '../api.js'
import AsyncState from '../components/AsyncState.vue'
import BookingInfo from '../components/BookingInfo.vue'
import { canPay, formatPrice, formatTime } from '../format.js'

const props = defineProps({
  id: { type: String, required: true },
})

const FAILURE_MESSAGES = {
  ebaõnnestunud: 'Makse ebaõnnestus. Broneering on alles ja sa saad uuesti proovida.',
  tühistatud: 'Makse katkestati. Broneering on alles ja sa saad uuesti proovida.',
}

const booking = ref(null)
const loading = ref(true)
const error = ref('')

const method = ref('kaart')
const testResult = ref('õnnestunud')
const paymentError = ref('')
const paidMessage = ref('')
const sending = ref(false)

async function load() {
  loading.value = true
  error.value = ''
  try {
    booking.value = await fetchBooking(props.id)
  } catch (err) {
    booking.value = null
    error.value = err.status === 404 ? 'Sellist broneeringut ei leitud.' : err.message
  } finally {
    loading.value = false
  }
}

watch(
  () => props.id,
  () => {
    paymentError.value = ''
    paidMessage.value = ''
    load()
  },
  { immediate: true },
)

async function pay() {
  sending.value = true
  paymentError.value = ''
  try {
    const result = await postPayment(booking.value.id, method.value, testResult.value)
    booking.value = result.booking
    if (result.payment.status === 'õnnestunud') {
      paidMessage.value = `Makse õnnestus. Makse viide: ${result.payment.reference}`
    } else {
      paymentError.value = FAILURE_MESSAGES[result.payment.status]
    }
  } catch (err) {
    await showError(err)
  } finally {
    sending.value = false
  }
}

async function cancel() {
  sending.value = true
  paymentError.value = ''
  try {
    booking.value = await postCancelBooking(booking.value.id)
  } catch (err) {
    await showError(err)
  } finally {
    sending.value = false
  }
}

async function showError(err) {
  paymentError.value = err.fields ? Object.values(err.fields).flat().join(' ') : err.message
  // 409: broneering on vahepeal makstud või tühistatud, näitame tegelikku olekut
  if (err.status === 409) await load()
}
</script>

<template>
  <p><RouterLink to="/minu-broneeringud">← Minu broneeringud</RouterLink></p>

  <AsyncState :loading="loading" :error="error" @retry="load">
    <template v-if="booking">
      <h1>{{ booking.screening.movie.title }}</h1>
      <BookingInfo :booking="booking" />

      <p v-if="paidMessage" class="limit-message" role="status">{{ paidMessage }}</p>
      <p v-if="paymentError" class="limit-message" role="alert">{{ paymentError }}</p>

      <template v-if="canPay(booking)">
        <h2>Maksmine</h2>
        <p>
          Maksa hiljemalt kell <strong>{{ formatTime(booking.expires_at) }}</strong>, muidu broneering tühistatakse ja kohad
          saavad vabaks.
        </p>
        <form class="form" @submit.prevent="pay">
          <fieldset class="choices">
            <legend>Makseviis</legend>
            <label><input v-model="method" type="radio" name="method" value="kaart" /> Kaart</label>
            <label><input v-model="method" type="radio" name="method" value="pangalink" /> Pangalink</label>
          </fieldset>
          <div class="field">
            <label for="test-result">Testmakse tulemus</label>
            <select id="test-result" v-model="testResult">
              <option value="õnnestunud">Makse õnnestub</option>
              <option value="ebaõnnestunud">Makse ebaõnnestub</option>
              <option value="tühistatud">Katkestan makse</option>
            </select>
            <span class="muted small">See on testmakse, raha ei liigu.</span>
          </div>
          <button type="submit" class="button primary" :disabled="sending">Maksa {{ formatPrice(booking.total) }}</button>
        </form>
        <p><button type="button" class="button" :disabled="sending" @click="cancel">Tühista broneering</button></p>
      </template>
      <p v-else-if="booking.status === 'tühistatud'">
        Broneering on tühistatud.
        <RouterLink :to="{ name: 'screening', params: { id: booking.screening.id } }">Vali kohad uuesti</RouterLink>
      </p>
      <p v-else-if="booking.status === 'ootel'" class="muted">Seanss on juba alanud, broneeringut maksta ei saa.</p>
    </template>
  </AsyncState>
</template>
