<!--
  Minu konto (/konto): sisselogitud kasutaja vaatab ja muudab enda andmeid.
  Ruuter laeb kasutaja enne lehe avamist, seega on currentUser siin olemas.
-->
<script setup>
import { reactive, ref } from 'vue'

import { currentUser, updateProfile } from '../auth.js'
import FormField from '../components/FormField.vue'

const { username, first_name, last_name, email, phone_number, date_of_birth } = currentUser.value
const form = reactive({ first_name, last_name, email, phone_number, date_of_birth: date_of_birth || '' })
const errors = ref({})
const message = ref('')
const saved = ref(false)
const sending = ref(false)

async function submit() {
  sending.value = true
  errors.value = {}
  message.value = ''
  saved.value = false
  try {
    // Tühi kuupäev saadetakse kui null, sest "" ei ole kuupäev
    await updateProfile({ ...form, date_of_birth: form.date_of_birth || null })
    saved.value = true
  } catch (err) {
    errors.value = err.fields || {}
    message.value = err.fields ? 'Andmeid ei salvestatud. Paranda märgitud väljad.' : err.message
  } finally {
    sending.value = false
  }
}
</script>

<template>
  <h1>Minu konto</h1>
  <p>Kasutajanimi: <strong>{{ username }}</strong></p>
  <form class="form" novalidate @submit.prevent="submit">
    <p v-if="message" class="error-text" role="alert">{{ message }}</p>
    <p v-if="saved" role="status">Andmed on salvestatud.</p>
    <FormField v-model="form.first_name" name="first_name" label="Eesnimi" autocomplete="given-name" :errors="errors.first_name" />
    <FormField v-model="form.last_name" name="last_name" label="Perekonnanimi" autocomplete="family-name" :errors="errors.last_name" />
    <FormField v-model="form.email" name="email" label="E-post" type="email" autocomplete="email" :errors="errors.email" />
    <FormField v-model="form.phone_number" name="phone_number" label="Telefon" type="tel" autocomplete="tel" :errors="errors.phone_number" />
    <FormField
      v-model="form.date_of_birth"
      name="date_of_birth"
      label="Sünnikuupäev (valikuline)"
      type="date"
      autocomplete="bday"
      :errors="errors.date_of_birth"
    />
    <button type="submit" class="button primary" :disabled="sending">Salvesta</button>
  </form>
</template>
