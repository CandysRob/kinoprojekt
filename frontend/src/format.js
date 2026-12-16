// Abifunktsioonid kuupäevade ja hindade näitamiseks. Aeg on alati Eesti aja järgi.

const timeZone = 'Europe/Tallinn'

// "2026-12-05T18:15:00+02:00" -> "05.12.2026". Ilma 2-digit valikuta tuleks "5.12.2026".
export const formatDate = (value) =>
  new Date(value).toLocaleDateString('et-EE', { timeZone, day: '2-digit', month: '2-digit', year: 'numeric' })

// "2026-10-28T18:15:00+02:00" -> "18:15"
export const formatTime = (value) =>
  new Date(value).toLocaleTimeString('et-EE', { timeZone, hour: '2-digit', minute: '2-digit' })

// "8.50" -> "8,50 €"
export const formatPrice = (value) => `${Number(value).toFixed(2).replace('.', ',')} €`

// [{ row: "A", number: 3 }, { row: "A", number: 4 }] -> "A3, A4". Tühistatud broneeringul kohti enam pole.
export const formatSeats = (seats) => seats.map((seat) => `${seat.row}${seat.number}`).join(', ') || 'vabastatud'

// Maksta saab ootel broneeringut, mille seanss pole veel alanud (sama reegel on backendis)
export const canPay = (booking) => booking.status === 'ootel' && new Date(booking.screening.starts_at) > new Date()

// "2026-09-17" -> "2026"
export const year = (date) => (date ? date.slice(0, 4) : '')

// Tänane kuupäev Eesti aja järgi, nt "2026-10-28" (sv-SE annab just sellise kuju)
export const today = () => new Date().toLocaleDateString('sv-SE', { timeZone })

// "Varsti kinos": väljalaskekuupäev on pärast tänast. Täna või varem välja tulnud film ei ole.
export const isComingSoon = (date) => Boolean(date) && date > today()

// Seansi keel ja subtiitrid: "inglise · subtiitrid: eesti, vene". Mõlemad väljad võivad puududa.
export const formatLanguage = (screening) =>
  [screening.language, screening.subtitles && `subtiitrid: ${screening.subtitles}`].filter(Boolean).join(' · ')

// Keskmine hinne ühe komakohaga: 4 -> "4,0"
export const formatRating = (value) => value.toFixed(1).replace('.', ',')

// Mitme seansi keeled korduseta. Kui seansid erinevad, näidatakse kõiki variante.
export const formatLanguages = (screenings) => [...new Set(screenings.map(formatLanguage))].filter(Boolean).join(' / ')

// Jagab nimekirja rühmadesse, järjekord jääb samaks: [{ key, items: [...] }]
export function groupBy(items, getKey) {
  const groups = new Map()
  for (const item of items) {
    const key = getKey(item)
    if (!groups.has(key)) groups.set(key, [])
    groups.get(key).push(item)
  }
  return [...groups].map(([key, list]) => ({ key, items: list }))
}

// "2026-12-18T18:15:00+02:00" -> "reede, 18. detsember"
export const formatDay = (value) =>
  new Date(value).toLocaleDateString('et-EE', { timeZone, weekday: 'long', day: 'numeric', month: 'long' })
