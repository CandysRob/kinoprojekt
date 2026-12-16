/**
 * Kõik päringud Django API-sse käivad läbi selle faili.
 *
 * Aadressid on suhtelised (/api/...). Arenduses suunab Vite need edasi
 * Djangole (vaata vite.config.js), seega brauser räägib ainult Vitega.
 */

async function request(path, options) {
  const response = await fetch(`/api/${path}`, options)
  if (!response.ok) {
    // Viga koos staatuskoodiga, et leht saaks 404 puhul näidata oma teadet
    const error = new Error(`Päring ebaõnnestus (${response.status}). Kas backend töötab?`)
    error.status = response.status
    // Vigase vormi (400) korral saadab Django iga välja vead: { username: ["..."] }
    error.fields = response.status === 400 ? await response.json() : null
    // Vastuolu (409), nt koht on juba broneeritud: { detail: "..." }
    if (response.status === 409) error.message = (await response.json()).detail
    throw error
  }
  return response.json()
}

const getJson = (path) => request(path)

const readCookie = (name) =>
  document.cookie
    .split('; ')
    .find((cookie) => cookie.startsWith(`${name}=`))
    ?.slice(name.length + 1)

async function sendJson(method, path, data = {}) {
  // Django võtab muutva päringu vastu ainult koos CSRF-märgiga. Märk on küpsises,
  // mille annab GET /api/auth/me/ (cinema/auth_views.py).
  if (!readCookie('csrftoken')) await fetchCurrentUser()
  return request(path, {
    method,
    headers: { 'Content-Type': 'application/json', 'X-CSRFToken': readCookie('csrftoken') },
    body: JSON.stringify(data),
  })
}

const postJson = (path, data) => sendJson('POST', path, data)

// GET /api/movies/ -> kõik filmid
// Kõik filtrid on valikulised ja töötavad koos:
//   search  - osa pealkirjast
//   genre   - žanri id
//   cinema  - kino id, ainult filmid, millel on seal tulevane seanss
//   date    - nt "2026-11-28", ainult filmid, millel on sel päeval seanss
export function fetchMovies({ search, genre, cinema, date } = {}) {
  const params = new URLSearchParams()
  if (search) params.set('search', search)
  if (genre) params.set('genre', genre)
  if (cinema) params.set('cinema', cinema)
  if (date) params.set('date', date)
  return getJson(`movies/?${params}`)
}

// GET /api/genres/ -> kõik žanrid
export const fetchGenres = () => getJson('genres/')

// GET /api/movies/5/ -> üks film
export const fetchMovie = (id) => getJson(`movies/${id}/`)

// GET /api/screenings/ -> tulevased seansid
// movieId korral ainult selle filmi omad, date korral (nt "2026-11-28") ainult selle päeva omad
export function fetchScreenings(movieId, date) {
  const params = new URLSearchParams()
  if (movieId) params.set('movie', movieId)
  if (date) params.set('date', date)
  return getJson(`screenings/?${params}`)
}

// GET /api/cinemas/ -> kõik kinod koos saalidega
export const fetchCinemas = () => getJson('cinemas/')

// GET /api/news/ -> 20 uusimat avaldatud uudist
export const fetchNews = () => getJson('news/')

// GET /api/reviews/?movie=5 -> ühe filmi arvustused, uusimad ees
export const fetchReviews = (movieId) => getJson(`reviews/?movie=${movieId}`)

// Kasutaja konto. Kõik vastavad kujul { user: {...} } või { user: null }.
export const fetchCurrentUser = () => getJson('auth/me/')
export const postRegister = (data) => postJson('auth/register/', data)
export const postLogin = (data) => postJson('auth/login/', data)
export const postLogout = () => postJson('auth/logout/')
export const patchCurrentUser = (data) => sendJson('PATCH', 'auth/me/', data)

// GET /api/bookings/ -> sisselogitud kasutaja enda broneeringud, uusimad ees
export const fetchBookings = () => getJson('bookings/')

// GET /api/bookings/7/ -> üks enda broneering, võõras annab 404
export const fetchBooking = (id) => getJson(`bookings/${id}/`)

// POST /api/bookings/7/payments/ -> { payment, booking }. Ka ebaõnnestunud makse on tavaline vastus,
// tulemus on väljal payment.status. testResult valib, mida testmakse vastab.
export const postPayment = (bookingId, method, testResult) =>
  postJson(`bookings/${bookingId}/payments/`, { method, test_result: testResult })

// POST /api/bookings/7/cancel/ -> tühistab maksmata broneeringu, kohad saavad vabaks
export const postCancelBooking = (id) => postJson(`bookings/${id}/cancel/`)

// POST /api/bookings/ -> uus broneering, seatIds on istekohtade id-d
export const postBooking = (screeningId, seatIds) => postJson('bookings/', { screening: screeningId, seats: seatIds })

// GET /api/screenings/5/ -> üks seanss (film, kino, saal, hind)
export const fetchScreening = (id) => getJson(`screenings/${id}/`)

// GET /api/screenings/5/seats/ -> { max_seats, rows: [{ row: "A", seats: [{ id, number, taken }] }] }
export const fetchSeatMap = (id) => getJson(`screenings/${id}/seats/`)

// POST /api/reviews/ -> lisab sisselogitud kasutaja arvustuse
export const postReview = (data) => postJson('reviews/', data)
