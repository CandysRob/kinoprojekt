<!--
  Üks vormi väli: silt, sisend ja Django saadetud veateated.

  Kasutamine:
    <FormField v-model="form.username" name="username" label="Kasutajanimi" :errors="errors.username" />
-->
<script setup>
defineProps({
  name: { type: String, required: true },
  label: { type: String, required: true },
  type: { type: String, default: 'text' },
  autocomplete: { type: String, default: null },
  hint: { type: String, default: '' },
  errors: { type: Array, default: () => [] },
})

const value = defineModel({ type: String })
</script>

<template>
  <div class="field">
    <label :for="name">{{ label }}</label>
    <input
      :id="name"
      v-model="value"
      :name="name"
      :type="type"
      :autocomplete="autocomplete"
      :aria-invalid="errors.length > 0"
      :aria-describedby="`${name}-info`"
    />
    <div :id="`${name}-info`" class="small">
      <p v-for="error in errors" :key="error" class="error-text">{{ error }}</p>
      <span v-if="hint && errors.length === 0" class="muted">{{ hint }}</span>
    </div>
  </div>
</template>
