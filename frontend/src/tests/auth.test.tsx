import { screen, waitFor } from '@testing-library/react'
import { expect, test, vi } from 'vitest'
import { account, click, fill, json, login, mockApi, mount, password, visit } from './workflows'

test('registration rejects mismatched passwords and submits matching credentials', async () => {
  const api = mockApi()
  mount('/register')
  fill(/full name/i, account.name)
  fill(/^email/i, account.email)
  const input = screen.getByLabelText(/^password$/i) as HTMLInputElement
  for (const length of [7, 8, 128, 129]) {
    fill(/^password$/i, '🎟'.repeat(length))
    expect(input.checkValidity()).toBe(length >= 8 && length <= 128)
  }
  fill(/^password$/i, password)
  fill(/confirm password/i, 'different')
  click(/register|create account/i)
  expect(await screen.findByText(/passwords.*match/i)).toBeVisible()
  expect(api.calls).toHaveLength(0)
  fill(/confirm password/i, password)
  click(/register|create account/i)
  await waitFor(() => expect(api.calls).toContainEqual(expect.objectContaining({
    method: 'POST', path: '/api/auth/register', body: { name: account.name, email: account.email, password },
  })))
  expect(await screen.findByText(/registered|account created|registration successful/i)).toBeVisible()
})

test('login requires credentials and displays the backend rejection', async () => {
  const api = mockApi()
  api.routes['POST /api/auth/login'] = () => json({ detail: 'Invalid email or password' }, 401)
  mount('/login')
  click(/^(log in|login|sign in)$/i)
  expect(api.calls).toHaveLength(0)
  fill(/^email/i, account.email)
  fill(/^password$/i, password)
  click(/^(log in|login|sign in)$/i)
  expect(await screen.findByText('Invalid email or password')).toBeVisible()
  expect(api.calls[0].body).toEqual({ email: account.email, password })
})

test.each(['/bookings', '/admin'])('signed-out visitor at %s is asked to log in', async path => {
  mockApi()
  mount(path)
  expect(await screen.findByRole('button', { name: /^(log in|login|sign in)$/i })).toBeVisible()
})

test('login persists on refresh and logout clears the session', async () => {
  mockApi()
  const first = await login()
  first.unmount()
  const second = mount('/bookings')
  expect(await screen.findByRole('heading', { name: /my bookings/i })).toBeVisible()
  click(/log\s*out|sign out/i)
  await screen.findByLabelText(/^email/i)
  second.unmount()
  mount('/bookings')
  expect(await screen.findByLabelText(/^email/i)).toBeVisible()
})

test('regular user cannot navigate directly to admin management', async () => {
  mockApi()
  const first = await login()
  expect(screen.queryByRole('link', { name: /admin/i })).not.toBeInTheDocument()
  first.unmount()
  mount('/admin')
  await waitFor(() => expect(screen.queryByText(/access denied|forbidden|not authorized/i)
    ?? screen.queryByRole('link', { name: /my bookings/i })).toBeVisible())
  expect(screen.queryByRole('button', { name: /create event/i })).not.toBeInTheDocument()
})

test('an expired saved session requires login again', async () => {
  mockApi()
  const first = await login()
  first.unmount()
  vi.setSystemTime(Date.now() + 31 * 60_000)
  mount('/bookings')
  expect(await screen.findByLabelText(/^email/i)).toBeVisible()
})

test('a protected API 401 returns the visitor to login', async () => {
  const api = mockApi()
  await login()
  api.routes['GET /api/bookings/me'] = () => json({ detail: 'Invalid authentication credentials' }, 401)
  await visit(/my bookings/i)
  expect(await screen.findByLabelText(/^email/i)).toBeVisible()
})
