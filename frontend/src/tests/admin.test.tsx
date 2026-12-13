import { fireEvent, screen, waitFor, within } from '@testing-library/react'
import { expect, test } from 'vitest'
import { click, event, fill, json, login, mockApi, mount } from './workflows'

async function dashboard() {
  await login(/admin dashboard/i)
  expect(await screen.findByRole('heading', { name: /event management|admin dashboard/i })).toBeVisible()
  await screen.findByRole('table')
}

test('administrators go straight to event management and have no customer navigation', async () => {
  const api = mockApi('admin')
  const view = await login(/admin dashboard/i)
  expect(await screen.findByRole('button', { name: /create event/i })).toBeVisible()
  expect(screen.queryByRole('link', { name: /discover events|my bookings/i })).not.toBeInTheDocument()
  view.unmount()
  mount('/bookings')
  expect(await screen.findByRole('button', { name: /create event/i })).toBeVisible()
  expect(api.calls.some(call => call.path === '/api/bookings/me')).toBe(false)
})

function completeForm() {
  fill(/event code/i, 'ART')
  fill(/event name/i, 'Print workshop')
  fill(/venue/i, 'Studio')
  fill(/category/i, 'Art')
  fill(/date.*time/i, '2099-05-01T12:30')
  fill(/ticket price/i, '99.99')
  fill(/available seats/i, '24')
}

test('administrator creates an event with integer paise and local time converted to UTC', async () => {
  const api = mockApi('admin')
  const created = { ...event, id: 13, event_code: 'ART', name: 'Print workshop', venue: 'Studio',
    category: 'Art', event_datetime: new Date('2099-05-01T12:30').toISOString(), ticket_price: 9999, seats_available: 24 }
  api.routes['POST /api/events'] = () => {
    api.routes['GET /api/events'] = () => json([event, created])
    return json(created, 201)
  }
  await dashboard()
  click(/create event/i)
  completeForm()
  fireEvent.click(within(screen.getByRole('dialog')).getByRole('button', { name: /save|create event/i }))
  expect(await within(screen.getByRole('table')).findByText(created.name)).toBeVisible()
  expect(api.calls.find(c => c.method === 'POST' && c.path === '/api/events')?.body).toEqual({
    event_code: 'ART', name: created.name, venue: 'Studio', category: 'Art',
    event_datetime: created.event_datetime, ticket_price: 9999, seats_available: 24,
  })
})

test('duplicate event code is explained to the administrator', async () => {
  const api = mockApi('admin')
  api.routes['POST /api/events'] = () => json({ detail: 'Event code already exists' }, 409)
  await dashboard()
  click(/create event/i)
  completeForm()
  fireEvent.click(within(screen.getByRole('dialog')).getByRole('button', { name: /save|create event/i }))
  expect(await screen.findByText('Event code already exists')).toBeVisible()
})

test('inventory conflict preserves edits and waits for a reviewed retry', async () => {
  const api = mockApi('admin')
  const attempts: string[] = []
  api.routes['PUT /api/events/12'] = call => {
    attempts.push(call.query.get('expected_seats_available') ?? '')
    if (attempts.length === 1) return json({ detail: {
      code: 'inventory_changed', message: 'Availability changed. Review the current seat count.',
      current_seats_available: 5,
    } }, 409)
    expect(call.body).toMatchObject({ venue: 'South Hall', seats_available: 5 })
    return json({ ...event, venue: 'South Hall', seats_available: 5 })
  }
  await dashboard()
  click(/edit/i)
  fill(/venue/i, 'South Hall')
  click(/save/i)
  expect(await screen.findByRole('alert')).toHaveTextContent(/availability changed/i)
  expect(attempts).toEqual(['8'])
  expect(screen.getByLabelText(/available seats/i)).toHaveValue(5)
  expect(screen.getByLabelText(/venue/i)).toHaveValue('South Hall')
  click(/save/i)
  await waitFor(() => expect(screen.queryByRole('dialog')).not.toBeInTheDocument())
  expect(attempts).toEqual(['8', '5'])
})

test('metadata edit preserves fresh inventory and shows updated venue', async () => {
  const api = mockApi('admin')
  await dashboard()
  click(/edit/i)
  fill(/venue/i, 'South Hall')
  api.routes['GET /api/events'] = () => json([{ ...event, seats_available: 7 }])
  const updated = { ...event, seats_available: 7, venue: 'South Hall' }
  api.routes['PUT /api/events/12'] = () => {
    api.routes['GET /api/events'] = () => json([updated])
    return json(updated)
  }
  click(/save/i)
  expect(await within(screen.getByRole('table')).findByText('South Hall')).toBeVisible()
  expect(api.calls.find(c => c.method === 'PUT')?.body).toMatchObject({ venue: 'South Hall', seats_available: 7 })
})

test.each([true, false])('delete requires confirmation and handles booking history (blocked=%s)', async blocked => {
  const api = mockApi('admin')
  api.routes['DELETE /api/events/12'] = () => {
    if (blocked) return json({ detail: 'Event has booking history' }, 409)
    api.routes['GET /api/events'] = () => json([])
    return new Response(null, { status: 204 })
  }
  await dashboard()
  click(/delete/i)
  expect(api.calls.some(c => c.method === 'DELETE')).toBe(false)
  fireEvent.click(within(screen.getByRole('dialog')).getByRole('button', { name: /confirm|delete/i }))
  await waitFor(() => expect(api.calls.some(c => c.method === 'DELETE')).toBe(true))
  if (blocked) {
    expect(await screen.findByText(/booking history/i)).toBeVisible()
    expect(within(screen.getByRole('table')).getByText(event.name)).toBeVisible()
  } else {
    await waitFor(() => expect(screen.queryByText(event.name)).not.toBeInTheDocument())
  }
})

test('add seats sends the increment and displays the refreshed inventory', async () => {
  const api = mockApi('admin')
  const updated = { ...event, seats_available: 58 }
  api.routes['POST /api/events/12/add-seats'] = () => {
    api.routes['GET /api/events'] = () => json([updated])
    return json(updated)
  }
  await dashboard()
  click(/add seats/i)
  const dialog = within(screen.getByRole('dialog'))
  fireEvent.change(dialog.getByRole('spinbutton'), { target: { value: '50' } })
  fireEvent.click(dialog.getByRole('button', { name: /add seats|confirm/i }))
  expect(await within(screen.getByRole('table')).findByText(/\b58\b/)).toBeVisible()
  expect(api.calls.find(c => c.path.endsWith('/add-seats'))?.body).toEqual({ seats: 50 })
})
