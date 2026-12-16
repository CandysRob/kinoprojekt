// Abifunktsioonid kuupäevade ja hindade näitamiseks. Aeg on alati Eesti aja järgi.

const timeZone = 'Europe/Tallinn'

// "2026-10-28T18:15:00+02:00" -> "28.10.2026"
export const formatDate = (value) => new Date(value).toLocaleDateString('et-EE', { timeZone })

// "2026-10-28T18:15:00+02:00" -> "18:15"
export const formatTime = (value) =>
  new Date(value).toLocaleTimeString('et-EE', { timeZone, hour: '2-digit', minute: '2-digit' })

// "8.50" -> "8,50 €"
export const formatPrice = (value) => `${Number(value).toFixed(2).replace('.', ',')} €`

// [{ row: "A", number: 3 }, { row: "A", number: 4 }] -> "A3, A4"
export const formatSeats = (seats) => seats.map((seat) => `${seat.row}${seat.number}`).join(', ')

// Maksta saab ootel broneeringut, mille seanss pole veel alanud (sama reegel on backendis)
export const canPay = (booking) => booking.status === 'ootel' && new Date(booking.screening.starts_at) > new Date()

// "2026-09-17" -> "2026"
export const year = (date) => (date ? date.slice(0, 4) : '')

// Tänane kuupäev Eesti aja järgi, nt "2026-10-28" (sv-SE annab just sellise kuju)
const today = () => new Date().toLocaleDateString('sv-SE', { timeZone })

// "Peagi kinos": väljalaskekuupäev on pärast tänast. Täna või varem välja tulnud film ei ole.
export const isComingSoon = (date) => Boolean(date) && date > today()
