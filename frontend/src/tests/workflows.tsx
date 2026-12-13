import { fireEvent, render, screen } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import { afterEach, vi } from 'vitest'
import { App } from '../App'

export const account = { id: 7, name: 'Asha Rao', email: 'asha@example.com', role: 'user' }
export const password = 'a test passphrase only'
export const event = {
  id: 12, event_code: 'JAZZ', name: 'City Jazz', venue: 'North Hall', category: 'Music',
  event_datetime: '2099-03-12T16:30:00Z', ticket_price: 12345, seats_available: 8,
  created_at: '2025-01-01T00:00:00Z', updated_at: '2025-01-01T00:00:00Z',
}
export const booking = {
  id: 83, event_id: event.id, event_code: event.event_code, event_name: event.name,
  venue: event.venue, category: event.category, event_datetime: event.event_datetime,
  tickets: 2, ticket_price_at_booking: 10025, total_price: 20050,
  booked_at: '2025-01-02T10:15:00Z', status: 'confirmed', cancelled_at: null as string | null,
}

export function mount(path: string) {
  return render(<MemoryRouter initialEntries={[path]}><App /></MemoryRouter>)
}

export function fill(label: RegExp, value: string) {
  fireEvent.change(screen.getByLabelText(label), { target: { value } })
}

export function click(name: RegExp) {
  fireEvent.click(screen.getByRole('button', { name }))
}

export function json(body: unknown, status = 200) {
  return Response.json(body, { status })
}

type Call = { method: string; path: string; query: URLSearchParams; body: unknown; headers: Headers }
type Handler = (call: Call) => Response | Promise<Response>

export function mockApi(role = 'user', expires = Math.floor(Date.now() / 1000) + 1800) {
  const encode = (value: unknown) => btoa(JSON.stringify(value)).replace(/=/g, '').replace(/\+/g, '-').replace(/\//g, '_')
  const token = [encode({ alg: 'HS256', typ: 'JWT' }), encode({ sub: '7', exp: expires }), 'test-signature'].join('.')
  const routes: Record<string, Handler> = {
    'POST /api/auth/login': () => json({ access_token: token, token_type: 'bearer', user: { ...account, role } }),
    'POST /api/auth/register': () => json(account, 201),
    'GET /api/events': () => json([event]),
    'GET /api/events/search': () => json([event]),
    'GET /api/bookings/me': () => json([]),
  }
  const calls: Call[] = []
  vi.stubGlobal('fetch', async (input: RequestInfo | URL, init?: RequestInit) => {
    const req = input instanceof Request ? new Request(input, init) : new Request(new URL(String(input), location.origin), init)
    const url = new URL(req.url)
    const raw = await req.text()
    const call = { method: req.method, path: url.pathname, query: url.searchParams,
      body: raw ? JSON.parse(raw) : undefined, headers: req.headers }
    calls.push(call)
    if (!call.path.startsWith('/api/auth/') && req.headers.get('Authorization') !== 'Bearer ' + token)
      return json({ detail: 'Invalid authentication credentials' }, 401)
    const handler = routes[req.method + ' ' + url.pathname]
    return handler ? handler(call) : json({ detail: 'Not found' }, 404)
  })
  return { calls, routes }
}

export async function login(destination = /my bookings/i) {
  const view = mount('/login')
  await screen.findByLabelText(/^email/i)
  fill(/^email/i, account.email)
  fill(/^password$/i, password)
  click(/^(log in|login|sign in)$/i)
  await screen.findByRole('link', { name: destination })
  return view
}

export async function visit(name: RegExp) {
  fireEvent.click(await screen.findByRole('link', { name }))
}

export function deferred<T>() {
  let resolve!: (value: T) => void
  const promise = new Promise<T>(done => { resolve = done })
  return { promise, resolve }
}

afterEach(() => {
  vi.unstubAllGlobals()
  vi.useRealTimers()
  localStorage.clear()
  sessionStorage.clear()
})
