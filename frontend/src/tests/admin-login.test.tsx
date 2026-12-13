import { screen } from '@testing-library/react'
import { expect, test, vi } from 'vitest'
import { account, click, fill, json, mockApi, mount, password, visit } from './workflows'

async function submitAdminLogin() {
  await screen.findByRole('heading', { name: 'Administrator login' })
  fill(/^email/i, account.email)
  fill(/^password$/i, password)
  click(/^log in$/i)
}

test('administrator login opens the dashboard and survives a refresh', async () => {
  mockApi('admin')
  const view = mount('/login')
  await visit(/^admin login$/i)
  await submitAdminLogin()
  expect(await screen.findByRole('button', { name: /create event/i })).toBeVisible()
  view.unmount()
  mount('/admin')
  expect(await screen.findByRole('button', { name: /create event/i })).toBeVisible()
})

test('regular credentials are refused without starting a session', async () => {
  const api = mockApi()
  mount('/admin/login')
  await submitAdminLogin()
  expect(await screen.findByText('Use an administrator account to sign in here.')).toBeVisible()
  expect(sessionStorage.length).toBe(0)
  expect(api.calls.map(call => call.path)).toEqual(['/api/auth/login'])
  await visit(/back to user login/i)
  expect(await screen.findByRole('heading', { name: 'Welcome back' })).toBeVisible()
})

test('administrator form validates input and displays invalid credentials', async () => {
  const api = mockApi('admin')
  api.routes['POST /api/auth/login'] = () => json({ detail: 'Invalid email or password' }, 401)
  mount('/admin/login')
  await screen.findByRole('heading', { name: 'Administrator login' })
  click(/^log in$/i)
  expect(api.calls).toHaveLength(0)
  click(/show password/i)
  expect(screen.getByLabelText(/^password$/i)).toHaveAttribute('type', 'text')
  await submitAdminLogin()
  expect(await screen.findByText('Invalid email or password')).toBeVisible()
})

test('expired administrator session cannot open the dashboard', async () => {
  mockApi('admin')
  const view = mount('/admin/login')
  await submitAdminLogin()
  await screen.findByRole('button', { name: /create event/i })
  view.unmount()
  vi.setSystemTime(Date.now() + 31 * 60_000)
  mount('/admin')
  expect(await screen.findByRole('heading', { name: 'Welcome back' })).toBeVisible()
  expect(screen.queryByRole('button', { name: /create event/i })).not.toBeInTheDocument()
})
