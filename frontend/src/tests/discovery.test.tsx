import { fireEvent, screen, waitFor } from '@testing-library/react'
import { expect, test } from 'vitest'
import { click, deferred, event, fill, json, login, mockApi } from './workflows'

test('upcoming event shows venue, category, price and availability', async () => {
  mockApi()
  await login()
  expect(await screen.findByText(event.name)).toBeVisible()
  expect(screen.getByText(event.venue)).toBeVisible()
  expect(screen.getByText(event.category)).toBeVisible()
  expect(screen.getByText(/₹\s*123\.45/)).toBeVisible()
  expect(screen.getByText(/8.*seats/i)).toBeVisible()
  expect(screen.getByRole('button', { name: /book tickets/i })).toBeEnabled()
})

test('search combines name, venue, category, dates and paise bounds; clear restores discovery', async () => {
  const api = mockApi()
  api.routes['GET /api/events/search'] = () => json([])
  await login()
  await screen.findByText(event.name)
  const filters = screen.queryByRole('button', { name: /^filters$/i })
  if (filters) fireEvent.click(filters)
  fill(/event name|search events/i, 'jazz')
  fill(/venue/i, 'north')
  fill(/category/i, 'Music')
  fill(/start date/i, '2099-03-01')
  fill(/end date/i, '2099-03-31')
  fill(/min.*price/i, '12.01')
  fill(/max.*price/i, '123.45')
  const apply = screen.queryByRole('button', { name: /apply|^search$/i })
  if (apply) fireEvent.click(apply)
  await waitFor(() => expect(api.calls.filter(c => c.path.endsWith('/search'))
    .map(c => Object.fromEntries(c.query))).toContainEqual({
    name: 'jazz', venue: 'north', category: 'Music', start_date: '2099-03-01',
    end_date: '2099-03-31', min_price: '1201', max_price: '12345',
  }))
  expect(await screen.findByText(/no .*events|no results/i)).toBeVisible()
  api.routes['GET /api/events/search'] = () => json([event])
  click(/clear filters/i)
  expect(await screen.findByText(event.name)).toBeVisible()
  expect(screen.getByLabelText(/event name|search events/i)).toHaveValue('')
})

test('loading and error states lead to a successful retry', async () => {
  const api = mockApi()
  const pending = deferred<Response>()
  api.routes['GET /api/events'] = () => pending.promise
  await login()
  expect(await screen.findByLabelText(/loading events/i)).toBeVisible()
  pending.resolve(json({ detail: 'Unable to load events' }, 503))
  expect(await screen.findByRole('button', { name: /retry|try again/i })).toBeVisible()
  api.routes['GET /api/events'] = () => json([event])
  click(/retry|try again/i)
  expect(await screen.findByText(event.name)).toBeVisible()
})

test.each([{ seats_available: 0 }, { event_datetime: '2000-01-01T00:00:00Z' }])(
  'booking is disabled when the event is unavailable (%o)', async change => {
    const api = mockApi()
    api.routes['GET /api/events'] = () => json([{ ...event, ...change }])
    await login()
    expect(await screen.findByRole('button', { name: /book tickets|sold out|started/i })).toBeDisabled()
  },
)
