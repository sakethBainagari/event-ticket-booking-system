import { fireEvent, screen, waitFor, within } from '@testing-library/react'
import { expect, test } from 'vitest'
import { booking, deferred, event, json, login, mockApi, visit } from './workflows'

async function openBooking() {
  await login()
  fireEvent.click(await screen.findByRole('button', { name: /book tickets/i }))
  return within(await screen.findByRole('dialog'))
}

test('quantity bounds and total are visible; one confirmation submits once and refreshes seats', async () => {
  const api = mockApi()
  const pending = deferred<Response>()
  api.routes['POST /api/events/12/book'] = () => pending.promise
  const dialog = await openBooking()
  expect(dialog.getByText(event.name)).toBeVisible()
  const quantity = dialog.getByRole('spinbutton')
  const confirm = dialog.getByRole('button', { name: /confirm booking/i })
  for (const invalid of ['0', '9', '1.5']) {
    fireEvent.change(quantity, { target: { value: invalid } })
    fireEvent.click(confirm)
    expect(api.calls.filter(c => c.path.endsWith('/book'))).toHaveLength(0)
  }
  fireEvent.change(quantity, { target: { value: '2' } })
  expect(dialog.getByText(/₹\s*246\.90/)).toBeVisible()
  fireEvent.click(confirm)
  fireEvent.click(confirm)
  await waitFor(() => expect(api.calls.filter(c => c.path.endsWith('/book')).map(c => c.body)).toEqual([{ tickets: 2 }]))
  expect(confirm).toBeDisabled()
  api.routes['GET /api/events'] = () => json([{ ...event, seats_available: 6 }])
  pending.resolve(json({ ...booking, ticket_price_at_booking: 12345, total_price: 24690 }, 201))
  expect(await screen.findByText(/booking confirmed|successfully booked/i)).toBeVisible()
  expect(await screen.findByText(/6.*seats/i)).toBeVisible()
})

test('insufficient seats from the backend is shown to the customer', async () => {
  const api = mockApi()
  api.routes['POST /api/events/12/book'] = () => json({ detail: 'Insufficient available seats' }, 409)
  const dialog = await openBooking()
  fireEvent.click(dialog.getByRole('button', { name: /confirm booking/i }))
  expect(await screen.findByText('Insufficient available seats')).toBeVisible()
})

test('history shows historical prices and limits cancellation to eligible bookings', async () => {
  const api = mockApi()
  api.routes['GET /api/bookings/me'] = () => json([
    booking, { ...booking, id: 84, event_name: 'Past concert', event_datetime: '2000-01-01T00:00:00Z' },
    { ...booking, id: 85, event_name: 'Cancelled concert', status: 'cancelled', cancelled_at: booking.booked_at },
  ])
  await login()
  await visit(/my bookings/i)
  expect(await screen.findByText('Past concert')).toBeVisible()
  expect(screen.getByText('Cancelled concert')).toBeVisible()
  expect(screen.getAllByText(/^confirmed$/i).length).toBeGreaterThan(0)
  expect(screen.getAllByText(/^cancelled$/i).length).toBeGreaterThan(0)
  expect(screen.getAllByText(/₹\s*100\.25/)[0]).toBeVisible()
  expect(screen.getAllByText(/₹\s*200\.50?/)[0]).toBeVisible()
  expect(screen.getAllByRole('button', { name: /cancel booking/i })).toHaveLength(1)
})

test('cancellation asks for confirmation and refreshes booking history', async () => {
  const api = mockApi()
  api.routes['GET /api/bookings/me'] = () => json([booking])
  const cancelled = { ...booking, status: 'cancelled', cancelled_at: '2026-01-02T05:30:00Z' }
  api.routes['POST /api/bookings/83/cancel'] = () => {
    api.routes['GET /api/bookings/me'] = () => json([cancelled])
    return json(cancelled)
  }
  await login()
  await visit(/my bookings/i)
  fireEvent.click(await screen.findByRole('button', { name: /cancel booking/i }))
  expect(api.calls.filter(c => c.path.endsWith('/cancel'))).toHaveLength(0)
  const dialog = within(screen.getByRole('dialog'))
  fireEvent.click(dialog.getByRole('button', { name: /confirm|yes.*cancel/i }))
  await waitFor(() => expect(api.calls.filter(c => c.path.endsWith('/bookings/me')).length).toBeGreaterThan(1))
  expect(screen.queryByRole('button', { name: /cancel booking/i })).not.toBeInTheDocument()
  expect(screen.getAllByText(/^cancelled$/i)[0]).toBeVisible()
})
