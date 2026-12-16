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

export async function loadUser() {
  try {
    currentUser.value = (await fetchCurrentUser()).user
  } catch {
    // Backend ei vasta: käitume nagu külastajaga. Leht ise näitab oma päringu viga.
    currentUser.value = null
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
