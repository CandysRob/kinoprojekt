/**
 * Sisselogitud kasutaja, ühine kõigile lehtedele.
 *
 * currentUser on null, kui keegi pole sisse logitud. Seda kasutavad päis
 * (AppHeader.vue), ruuter (router.js) ja konto lehed. Tegelikku seanssi hoiab
 * Django, siin on ainult koopia lehe joonistamiseks.
 */
import { ref } from 'vue'

import { fetchCurrentUser, patchCurrentUser, postLogin, postLogout, postRegister } from './api.js'

export const currentUser = ref(null)

// Veateade, kui backend ei vastanud ja me ei tea, kas kasutaja on sisse logitud
export const userError = ref('')

export async function loadUser() {
  try {
    currentUser.value = (await fetchCurrentUser()).user
    userError.value = ''
  } catch (err) {
    // Backend ei vasta: see ei tähenda, et kasutaja on välja logitud, seega currentUser jääb samaks
    userError.value = err.message
  }
}

export async function register(form) {
  currentUser.value = (await postRegister(form)).user
}

export async function login(form) {
  currentUser.value = (await postLogin(form)).user
}

export async function updateProfile(form) {
  currentUser.value = (await patchCurrentUser(form)).user
}

export async function logout() {
  currentUser.value = (await postLogout()).user
}

// Kuhu minna pärast sisselogimist: ?next=/konto -> "/konto". Lubame ainult oma lehe aadresse.
export function nextPath(route) {
  const next = route.query.next
  return typeof next === 'string' && /^\/(?![/\\])/.test(next) ? next : '/'
}
