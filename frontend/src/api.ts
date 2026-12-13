import { useEffect, useState } from 'react'

export type Session = {
  access_token: string
  token_type: string
  user: { id: number; name: string; email: string; role: string }
}
export type EventData = {
  id: number
  name: string
  event_code: string
  venue: string
  category: string
  event_datetime: string
  ticket_price: number
  seats_available: number
}
export type Booking = {
  id: number
  event_id: number
  event_name: string
  venue: string
  category: string
  event_datetime: string
  tickets: number
  ticket_price_at_booking: number
  total_price: number
  booked_at: string
  status: 'confirmed' | 'cancelled'
  cancelled_at: string | null
}

export const key = 'eventora.session'
export class InventoryConflict extends Error {
  readonly seats: number
  constructor(message: string, seats: number) {
    super(message)
    this.seats = seats
  }
}
export function expiry(session: Session): number {
  const payload = session.access_token
    .split('.')[1]
    .replace(/-/g, '+')
    .replace(/_/g, '/')
  return JSON.parse(atob(payload)).exp * 1000
}
export function readSession(): Session | null {
  try {
    const saved = JSON.parse(sessionStorage.getItem(key) || 'null')
    if (saved?.user && expiry(saved) > Date.now()) return saved
  } catch {
    /* Invalid or expired session */
  }
  sessionStorage.removeItem(key)
  return null
}

export function api(path: string, method: 'DELETE'): Promise<void>
export function api<T>(
  path: string,
  method?: 'GET' | 'POST' | 'PUT',
  body?: unknown,
  signal?: AbortSignal,
): Promise<T>
export async function api<T>(
  path: string,
  method = 'GET',
  body?: unknown,
  signal?: AbortSignal,
): Promise<T | void> {
  const token = readSession()?.access_token
  const headers = new Headers()
  if (token) headers.set('Authorization', 'Bearer ' + token)
  if (body !== undefined) headers.set('Content-Type', 'application/json')
  let response: Response
  try {
    response = await fetch('/api' + path, {
      method,
      headers,
      signal,
      body: JSON.stringify(body),
    })
  } catch (error) {
    if (signal?.aborted) throw error
    throw new Error(
      'Unable to reach Eventora. Check your connection and try again.',
    )
  }
  if (!response.ok) {
    if (
      response.status === 401 &&
      !path.startsWith('/auth/') &&
      token === readSession()?.access_token
    )
      window.dispatchEvent(new Event('eventora:expired'))
    const { detail } = await response.json().catch(() => ({}))
    if (response.status === 409 && detail?.code === 'inventory_changed')
      throw new InventoryConflict(detail.message, detail.current_seats_available)
    throw new Error(
      Array.isArray(detail)
        ? detail
            .map((item) => item.loc.slice(1).join('.') + ' — ' + item.msg)
            .join('; ')
        : detail ||
            (response.status === 403
              ? 'Administrator access required'
              : 'Request failed. Please try again.'),
    )
  }
  return response.status === 204 ? undefined : response.json()
}

export function useList<T>(path: string) {
  const [rows, setRows] = useState<T[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [revision, setRevision] = useState(0)
  useEffect(() => {
    const controller = new AbortController()
    setLoading(true)
    setError('')
    api<T[]>(path, 'GET', undefined, controller.signal)
      .then((data) => {
        if (!controller.signal.aborted) setRows(data)
      })
      .catch((e) => {
        if (!controller.signal.aborted) setError(e.message)
      })
      .finally(() => {
        if (!controller.signal.aborted) setLoading(false)
      })
    return () => controller.abort()
  }, [path, revision])
  return { rows, loading, error, refresh: () => setRevision((v) => v + 1) }
}

export const money = (paise: number) =>
  new Intl.NumberFormat('en-IN', { style: 'currency', currency: 'INR' }).format(
    paise / 100,
  )
export function paise(value: string) {
  if (!/^\d+(\.\d{1,2})?$/.test(value))
    throw new Error('Enter a non-negative price with up to two decimal places.')
  const [whole, fraction = ''] = value.split('.')
  const amount = Number(whole + fraction.padEnd(2, '0'))
  if (!Number.isSafeInteger(amount))
    throw new Error('Price exceeds the supported range.')
  return amount
}
export const when = (date: string) =>
  new Date(date).toLocaleString(undefined, {
    dateStyle: 'medium',
    timeStyle: 'short',
  })
export function useNow() {
  const [now, setNow] = useState(Date.now)
  useEffect(() => {
    const timer = setInterval(() => setNow(Date.now()), 1000)
    return () => clearInterval(timer)
  }, [])
  return now
}
