<!--
  Sisselogimine (/logi-sisse). Kui kasutaja suunati siia kaitstud lehelt,
  on selle aadress ?next= sees ja pärast sisselogimist läheb ta sinna tagasi.
-->
<script setup>
import { reactive, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'

import { login, nextPath } from '../auth.js'
import FormField from '../components/FormField.vue'

const route = useRoute()
const router = useRouter()

const form = reactive({ username: '', password: '' })
const errors = ref({})
const message = ref('')
const sending = ref(false)

async function submit() {
  sending.value = true
  errors.value = {}
  message.value = ''
  try {
    await login(form)
    await router.push(nextPath(route))
  } catch (err) {
    errors.value = err.fields || {}
    // non_field_errors: "Vale kasutajanimi või parool."
    message.value = err.fields ? (err.fields.non_field_errors || []).join(' ') : err.message
  } finally {
    sending.value = false
  }
}
</script>

<template>
  <h1>Logi sisse</h1>
  <!-- novalidate: vead näitab Django eesti keeles, mitte brauser oma keeles -->
  <form class="form" novalidate @submit.prevent="submit">
    <p v-if="message" class="error-text" role="alert">{{ message }}</p>
    <FormField v-model="form.username" name="username" label="Kasutajanimi" autocomplete="username" :errors="errors.username" />
    <FormField
      v-model="form.password"
      name="password"
      label="Parool"
      type="password"
      autocomplete="current-password"
      :errors="errors.password"
    />
    <button type="submit" class="button primary" :disabled="sending">Logi sisse</button>
  </form>
  <p>Kontot veel pole? <RouterLink :to="{ name: 'register', query: route.query }">Registreeru</RouterLink></p>
</template>
