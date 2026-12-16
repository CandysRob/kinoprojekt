<!--
  Filmi otsing päises. Luubi vajutamisel avaneb riba, kuhu saab pealkirja kirjutada.

  Otsitav tekst on aadressis: /?otsing=täht. Seega töötab otsing igalt lehelt,
  tulemust saab jagada lingiga ja see jääb alles ka lehe uuesti laadimisel.
  Filmid küsib backendilt FilmsView.vue, mis loeb teksti samast aadressist.

  Aadress muutub siis, kui kasutaja pole 300 ms midagi kirjutanud (või vajutab
  Enter), muidu tuleks iga tähe kohta eraldi päring.
-->
<script setup>
import { nextTick, onUnmounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'

import { searchFromRoute } from '../search.js'

const route = useRoute()
const router = useRouter()

const open = ref(false)
const text = ref('')
const input = ref(null)
const toggleButton = ref(null)

let timer = null
function stopTimer() {
  clearTimeout(timer)
  timer = null
}
onUnmounted(stopTimer)

function search() {
  stopTimer()
  const value = text.value.trim()
  if (value === searchFromRoute(route)) return
  const target = { name: 'films', query: value ? { otsing: value } : {} }
  // Filmide lehel asendame aadressi, et iga täht ei tekitaks brauseri ajalukku uut kirjet
  if (route.name === 'films') router.replace(target)
  else router.push(target)
}

function onInput() {
  stopTimer()
  timer = setTimeout(search, 300)
}

async function openSearch() {
  open.value = true
  await nextTick() // väli tekib lehele alles pärast järgmist joonistamist
  input.value.focus()
}

// Sulgemine tühjendab ka otsingu, muidu oleks nimekiri filtreeritud, aga põhjust poleks näha
function closeSearch() {
  open.value = false
  text.value = ''
  search()
  toggleButton.value.focus()
}

// Aadress muutus mujalt: leht avati otsingu lingiga, "Näita kõiki filme" või brauseri tagasi-nupp
watch(
  () => searchFromRoute(route),
  (value) => {
    // Kasutaja kirjutab parasjagu edasi, tema teksti üle ei kirjuta
    if (timer || value === text.value.trim()) return
    text.value = value
    open.value = value !== ''
  },
  { immediate: true },
)

// Teisele lehele minnes paneme riba kinni
watch(
  () => route.name,
  (name) => {
    if (name === 'films') return
    stopTimer()
    text.value = ''
    open.value = false
  },
)
</script>

<template>
  <form class="header-search" role="search" @submit.prevent="search" @keydown.esc="closeSearch">
    <input
      v-if="open"
      id="header-search"
      ref="input"
      v-model="text"
      type="text"
      enterkeyhint="search"
      placeholder="Filmi pealkiri"
      aria-label="Filmi pealkiri"
      autocomplete="off"
      @input="onInput"
    />
    <button
      ref="toggleButton"
      type="button"
      class="icon-button"
      :aria-expanded="open"
      :aria-label="open ? 'Sulge otsing' : 'Ava otsing'"
      :title="open ? 'Sulge otsing' : 'Otsi'"
      @click="open ? closeSearch() : openSearch()"
    >
      <svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true">
        <path v-if="open" d="M6 6l12 12M18 6L6 18" />
        <template v-else>
          <circle cx="10.5" cy="10.5" r="6.5" />
          <path d="M15.5 15.5L21 21" />
        </template>
      </svg>
    </button>
  </form>
</template>
