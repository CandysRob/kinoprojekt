<!--
  Registreerumine (/registreeru). Kõik kontrollid teeb Django (RegisterSerializer),
  leht näitab vead vastava välja all. Pärast registreerumist on kasutaja sisse logitud.
-->
<script setup>
import { reactive, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'

import { nextPath, register } from '../auth.js'
import FormField from '../components/FormField.vue'

const route = useRoute()
const router = useRouter()

const form = reactive({
  username: '',
  email: '',
  first_name: '',
  last_name: '',
  phone_number: '',
  date_of_birth: '',
  password: '',
  password_repeat: '',
})
const errors = ref({})
const message = ref('')
const sending = ref(false)

async function submit() {
  sending.value = true
  errors.value = {}
  message.value = ''
  try {
    // Tühi kuupäev saadetakse kui null, sest "" ei ole kuupäev
    await register({ ...form, date_of_birth: form.date_of_birth || null })
    await router.push(nextPath(route))
  } catch (err) {
    errors.value = err.fields || {}
    message.value = err.fields ? 'Kontot ei loodud. Paranda märgitud väljad.' : err.message
  } finally {
    sending.value = false
  }
}
</script>

<template>
  <h1>Registreeru</h1>
  <form class="form" novalidate @submit.prevent="submit">
    <p v-if="message" class="error-text" role="alert">{{ message }}</p>
    <FormField v-model="form.username" name="username" label="Kasutajanimi" autocomplete="username" :errors="errors.username" />
    <FormField v-model="form.email" name="email" label="E-post" type="email" autocomplete="email" :errors="errors.email" />
    <FormField v-model="form.first_name" name="first_name" label="Eesnimi" autocomplete="given-name" :errors="errors.first_name" />
    <FormField v-model="form.last_name" name="last_name" label="Perekonnanimi" autocomplete="family-name" :errors="errors.last_name" />
    <FormField v-model="form.phone_number" name="phone_number" label="Telefon" type="tel" autocomplete="tel" :errors="errors.phone_number" />
    <FormField
      v-model="form.date_of_birth"
      name="date_of_birth"
      label="Sünnikuupäev (valikuline)"
      type="date"
      autocomplete="bday"
      :errors="errors.date_of_birth"
    />
    <FormField
      v-model="form.password"
      name="password"
      label="Parool"
      type="password"
      autocomplete="new-password"
      hint="Vähemalt 8 märki, mitte ainult numbrid."
      :errors="errors.password"
    />
    <FormField
      v-model="form.password_repeat"
      name="password_repeat"
      label="Parool uuesti"
      type="password"
      autocomplete="new-password"
      :errors="errors.password_repeat"
    />
    <!-- NFR-L1. Kui kogume uusi andmeid või kasutame neid teisiti, tuleb ka see tekst muuta. -->
    <p class="muted small">
      Hoiame sinu nime, e-posti, telefoni ja soovi korral sünnikuupäeva, et pidada sinu kontot ja broneeringuid.
      Avalikult näidatakse ainult arvustuse juures sinu eesnime ja perekonnanime esitähte.
    </p>
    <button type="submit" class="button primary" :disabled="sending">Loo konto</button>
  </form>
  <p>Konto on juba olemas? <RouterLink :to="{ name: 'login', query: route.query }">Logi sisse</RouterLink></p>
</template>
