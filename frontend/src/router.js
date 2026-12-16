/**
 * Millise aadressi peal millist lehte näidatakse.
 *
 * Need on FRONTENDI aadressid (lehed). Backendi aadressid (/api/...) on
 * failis cinema/api_urls.py.
 */
import { createRouter, createWebHistory } from 'vue-router'

import { currentUser, loadUser, userError } from './auth.js'
import AccountView from './views/AccountView.vue'
import BookingView from './views/BookingView.vue'
import CinemasView from './views/CinemasView.vue'
import FilmDetailView from './views/FilmDetailView.vue'
import FilmsView from './views/FilmsView.vue'
import LoginView from './views/LoginView.vue'
import MyBookingsView from './views/MyBookingsView.vue'
import NewsView from './views/NewsView.vue'
import NotFoundView from './views/NotFoundView.vue'
import RegisterView from './views/RegisterView.vue'
import ScreeningsView from './views/ScreeningsView.vue'
import SeatMapView from './views/SeatMapView.vue'

const routes = [
  { path: '/', name: 'films', component: FilmsView },
  // :id on aadressi osa, props: true annab selle lehele propsina "id"
  { path: '/filmid/:id', name: 'film', component: FilmDetailView, props: true },
  { path: '/seansid', name: 'screenings', component: ScreeningsView },
  // Seansi istekohtade kaart
  { path: '/seansid/:id', name: 'screening', component: SeatMapView, props: true },
  { path: '/kinod', name: 'cinemas', component: CinemasView },
  { path: '/uudised', name: 'news', component: NewsView },
  { path: '/registreeru', name: 'register', component: RegisterView },
  { path: '/logi-sisse', name: 'login', component: LoginView },
  // requiresAuth: lehte näeb ainult sisselogitud kasutaja (vt beforeEach allpool)
  { path: '/konto', name: 'account', component: AccountView, meta: { requiresAuth: true } },
  { path: '/minu-broneeringud', name: 'bookings', component: MyBookingsView, meta: { requiresAuth: true } },
  // Ühe broneeringu leht, kus saab ka maksta
  { path: '/minu-broneeringud/:id', name: 'booking', component: BookingView, props: true, meta: { requiresAuth: true } },
  // Kõik muud aadressid. Peab olema viimane.
  { path: '/:pathMatch(.*)*', name: 'not-found', component: NotFoundView },
]

const router = createRouter({
  history: createWebHistory(),
  routes,
  scrollBehavior: () => ({ top: 0 }),
})

// Enne kaitstud lehe avamist küsime backendilt, kas kasutaja on (ikka veel) sisse logitud.
// Kui ei ole, läheb ta sisselogimise lehele ja pärast sisselogimist siia tagasi (next).
// Kui backend ei vasta, jääb aadress samaks ja App.vue näitab lehe asemel viga.
router.beforeEach(async (to) => {
  if (!to.meta.requiresAuth) return true
  await loadUser()
  return currentUser.value || userError.value ? true : { name: 'login', query: { next: to.fullPath } }
})

export default router
