<!--
  "Varsti kinos" ühes reas. Kui kõik filmid ei mahu ekraanile, on paremal nool,
  mis kerib rida edasi, ja pärast kerimist vasakul nool tagasi. Telefonis saab
  rida ka sõrmega lükata.
-->
<script setup>
import { nextTick, onMounted, onUnmounted, ref, watch } from 'vue'

import FilmCard from './FilmCard.vue'

const props = defineProps({
  films: { type: Array, required: true },
})

const row = ref(null)
const canGoBack = ref(false)
const canGoForward = ref(false)

// Kas vasakul või paremal on veel filme, mida praegu näha ei ole
function updateArrows() {
  if (!row.value) return
  const { scrollLeft, clientWidth, scrollWidth } = row.value
  // 1 px varu, sest brauser võib kerimise asukoha ümardada
  canGoBack.value = scrollLeft > 1
  canGoForward.value = scrollLeft + clientWidth < scrollWidth - 1
}

// direction: 1 edasi, -1 tagasi. Kerib peaaegu terve ekraanitäie, CSS teeb liikumise sujuvaks.
function scroll(direction) {
  row.value.scrollBy({ left: direction * row.value.clientWidth * 0.8 })
}

// Akna suuruse muutmisel võib ritta mahtuda rohkem või vähem filme
let observer
onMounted(() => {
  observer = new ResizeObserver(updateArrows)
  observer.observe(row.value)
})
onUnmounted(() => observer.disconnect())

watch(
  () => props.films,
  async () => {
    await nextTick() // mõõta saab alles siis, kui uued kaardid on lehel
    updateArrows()
  },
)
</script>

<template>
  <section class="coming-soon" aria-labelledby="coming-soon">
    <h2 id="coming-soon">Varsti kinos</h2>
    <div class="film-row-wrap">
      <button v-if="canGoBack" type="button" class="row-arrow left" aria-label="Eelmised filmid" @click="scroll(-1)">
        <svg viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M15 5l-7 7 7 7" /></svg>
      </button>
      <div ref="row" class="film-row" @scroll.passive="updateArrows">
        <FilmCard v-for="film in films" :key="film.id" :film="film" compact />
      </div>
      <button v-if="canGoForward" type="button" class="row-arrow right" aria-label="Järgmised filmid" @click="scroll(1)">
        <svg viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M9 5l7 7-7 7" /></svg>
      </button>
    </div>
  </section>
</template>
