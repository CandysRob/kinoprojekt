<!-- Minu konto (/konto): sisselogitud kasutaja enda andmed. Ruuter laeb kasutaja enne lehe avamist. -->
<script setup>
import { currentUser } from '../auth.js'
import { formatDate } from '../format.js'
</script>

<template>
  <h1>Minu konto</h1>
  <dl v-if="currentUser" class="account-data">
    <dt>Kasutajanimi</dt>
    <dd>{{ currentUser.username }}</dd>
    <dt>Nimi</dt>
    <dd>{{ currentUser.first_name }} {{ currentUser.last_name }}</dd>
    <dt>E-post</dt>
    <dd>{{ currentUser.email }}</dd>
    <dt>Telefon</dt>
    <dd>{{ currentUser.phone_number }}</dd>
    <dt>Sünnikuupäev</dt>
    <dd>{{ currentUser.date_of_birth ? formatDate(currentUser.date_of_birth) : 'määramata' }}</dd>
  </dl>
</template>
