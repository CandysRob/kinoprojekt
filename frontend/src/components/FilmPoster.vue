<!-- Filmi plakat. Kui aadressi pole või pilt ei avane, näidatakse halli kasti pealkirjaga. -->
<script setup>
import { ref, watch } from 'vue'

const props = defineProps({
  title: { type: String, required: true },
  url: { type: String, default: null },
})

const failed = ref(false)
// Teise filmi plakat võib jälle avaneda
watch(() => props.url, () => (failed.value = false))
</script>

<template>
  <img v-if="url && !failed" :src="url" :alt="title" class="poster" @error="failed = true" />
  <div v-else class="poster placeholder" role="img" :aria-label="title">{{ title }}</div>
</template>
