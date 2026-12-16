<!--
  Lehe päis: üleval nimi, selle all menüü eraldi real. Menüüs on vasakul lehed,
  paremal otsing ja konto.

  RouterLink vahetab lehte ilma kogu lehte uuesti laadimata.
  Külastaja näeb sisselogimise linke, sisselogitud kasutaja oma nime ja väljalogimise nuppu.
-->
<script setup>
import { onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'

import { currentUser, loadUser, logout } from '../auth.js'
import HeaderSearch from './HeaderSearch.vue'

const route = useRoute()
const router = useRouter()

onMounted(loadUser)

async function logoutAndLeave() {
  try {
    await logout()
  } catch {
    // Näiteks logiti välja teises aknas: küsime backendilt tegeliku seisu
    await loadUser()
  }
  // Kaitstud lehele väljalogitud kasutaja jääda ei saa
  if (!currentUser.value && route.meta.requiresAuth) router.push({ name: 'login' })
}
</script>

<template>
  <header class="site-header">
    <div class="header-top">
      <RouterLink to="/" class="brand">Kinoprojekt</RouterLink>
    </div>
    <nav class="site-nav" aria-label="Peamenüü">
      <RouterLink to="/">Filmid</RouterLink>
      <RouterLink to="/seansid">Seansid</RouterLink>
      <RouterLink to="/kinod">Kinod</RouterLink>
      <RouterLink to="/uudised">Uudised</RouterLink>
      <HeaderSearch class="nav-right" />
      <template v-if="currentUser">
        <RouterLink to="/minu-broneeringud">Minu broneeringud</RouterLink>
        <RouterLink to="/konto">{{ currentUser.first_name || currentUser.username }}</RouterLink>
        <button type="button" class="button" @click="logoutAndLeave">Logi välja</button>
      </template>
      <template v-else>
        <RouterLink to="/logi-sisse">Logi sisse</RouterLink>
        <RouterLink to="/registreeru">Registreeru</RouterLink>
      </template>
    </nav>
  </header>
</template>
