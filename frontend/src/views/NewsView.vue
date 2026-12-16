<!--
  Uudiste leht (/uudised): avaldatud uudised, uusimad ees.
  Andmed tulevad GET /api/news/ kaudu (vahemälus 5 min, vt README "Vahemälu plaan").
-->
<script setup>
import { onMounted, ref } from 'vue'

import { fetchNews } from '../api.js'
import AsyncState from '../components/AsyncState.vue'
import { formatDate } from '../format.js'

const news = ref([])
const loading = ref(true)
const error = ref('')

async function load() {
  loading.value = true
  error.value = ''
  try {
    news.value = await fetchNews()
  } catch (err) {
    error.value = err.message
  } finally {
    loading.value = false
  }
}

onMounted(load)
</script>

<template>
  <h1>Uudised</h1>

  <AsyncState :loading="loading" :error="error" :empty="news.length === 0" empty-text="Uudiseid veel pole." @retry="load">
    <article v-for="item in news" :key="item.id" class="news-item">
      <h2>{{ item.title }}</h2>
      <p class="muted small">
        {{ formatDate(item.published_at) }} · {{ item.cinema ? item.cinema.name : 'Kõik kinod' }}
      </p>
      <!-- alt="": pilt on kaunistus, sisu on tekstis -->
      <img v-if="item.image_url" :src="item.image_url" alt="" class="news-image" loading="lazy" />
      <p v-for="(paragraph, index) in item.body.split('\n\n')" :key="index">{{ paragraph }}</p>
    </article>
  </AsyncState>
</template>
