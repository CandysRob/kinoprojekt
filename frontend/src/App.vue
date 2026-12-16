<!--
  Põhikomponent: päis ja jalus on igal lehel samad.
  <RouterView> asemele paneb Vue Router praeguse aadressi lehe (router.js).
-->
<script setup>
import { computed, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'

import { currentUser, userError } from './auth.js'
import AppHeader from './components/AppHeader.vue'
import AsyncState from './components/AsyncState.vue'

const route = useRoute()
const router = useRouter()

// Kaitstud leht vajab kasutajat. Kui backend ei vastanud, näitame lehe asemel viga.
const error = computed(() => (route.meta.requiresAuth && !currentUser.value ? userError.value : ''))
const loading = ref(false)

async function retry() {
  loading.value = true
  // force: sama aadress, aga ruuter küsib kasutaja uuesti (router.js beforeEach)
  await router.replace({ path: route.path, query: route.query, force: true })
  loading.value = false
}
</script>

<template>
  <AppHeader />
  <main class="page" :class="{ wide: route.name === 'films' }">
    <AsyncState :loading="loading" :error="error" @retry="retry">
      <RouterView />
    </AsyncState>
  </main>
  <footer class="site-footer">Õppeprojekt: kinod, seansid ja demoarvustused on väljamõeldud.</footer>
</template>
