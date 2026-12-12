import { useState } from 'react'
import { api, money, useList, useNow, when, type Booking } from './api'
import { Modal, Notice, useAction } from './ui'

export function History() {
  const list = useList<Booking>('/bookings/me'),
    now = useNow(),
    action = useAction()
  const [filter, setFilter] = useState('all'),
    [selected, select] = useState<Booking | null>(null),
    [success, setSuccess] = useState('')
  const rows = list.rows.filter(
    (row) => filter === 'all' || row.status === filter,
  )
  return (
    <>
      <h1>My Bookings</h1>
      <div className="tabs">
        {['all', 'confirmed', 'cancelled'].map((tab) => (
          <button
            key={tab}
            aria-pressed={tab === filter}
            onClick={() => setFilter(tab)}
          >
            {tab === 'all' ? 'All bookings' : tab}
          </button>
        ))}
      </div>
      {success && (
        <p className="success" role="status">
          {success}
        </p>
      )}
      {list.loading ? (
        <p>Loading bookings…</p>
      ) : list.error ? (
        <>
          <Notice error={list.error} />
          <button onClick={list.refresh}>Retry</button>
        </>
      ) : rows.length === 0 ? (
        <p className="empty">
          No {filter === 'all' ? '' : filter} bookings yet.
        </p>
      ) : (
        rows.map((row) => (
          <article className="stub" key={row.id}>
            <div>
              <span className="eyebrow">
                {row.category} · Booking #{row.id}
              </span>
              <h2>{row.event_name}</h2>
              <p>
                {when(row.event_datetime)} · {row.venue}
              </p>
              <small>Booked {when(row.booked_at)}</small>
            </div>
            <div>
              <span className={'pill ' + row.status}>{row.status}</span>
              <p>
                {row.tickets} × {money(row.ticket_price_at_booking)}
              </p>
              <strong>Total {money(row.total_price)}</strong>
              {row.status === 'confirmed' &&
                Date.parse(row.event_datetime) > now && (
                  <button className="text-btn" onClick={() => select(row)}>
                    Cancel booking
                  </button>
                )}
            </div>
          </article>
        ))
      )}
      {selected && (
        <Modal
          title="Cancel this booking?"
          close={() => select(null)}
          busy={action.busy}
        >
          <p>
            Your {selected.tickets} ticket(s) for {selected.event_name} will be
            released.
          </p>
          <Notice error={action.error} />
          <button
            disabled={action.busy}
            onClick={() =>
              action.run(async () => {
                await api('/bookings/' + selected.id + '/cancel', 'POST')
                select(null)
                setSuccess('Booking cancelled.')
                list.refresh()
              })
            }
          >
            Confirm cancellation
          </button>
        </Modal>
      )}
    </>
  )
}
