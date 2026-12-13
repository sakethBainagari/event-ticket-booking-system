import { useState, type FormEvent } from 'react'
import { Plus, Pencil, Trash2, Armchair } from 'lucide-react'
import { api, InventoryConflict, money, paise, when, useList, type EventData } from './api'
import { Modal, Notice, useAction } from './ui'

type Task =
  { kind: 'create' } | { kind: 'edit' | 'delete' | 'seats'; event: EventData }
const titles = {
  create: 'Create event',
  edit: 'Edit event',
  delete: 'Delete event',
  seats: 'Add seats',
}

function localInput(timestamp: string) {
  const date = new Date(timestamp)
  return new Date(date.getTime() - date.getTimezoneOffset() * 60000)
    .toISOString()
    .slice(0, 19)
}
function ManageDialog({
  task,
  close,
  done,
}: {
  task: Task
  close: () => void
  done: (message: string) => void
}) {
  const event = task.kind === 'create' ? undefined : task.event
  const [reviewSeats, setReviewSeats] = useState<number | null>(null)
  const action = useAction()
  function submit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault()
    const form = new FormData(e.currentTarget)
    const value = (key: string) => String(form.get(key) ?? '').trim()
    void action.run(async () => {
      if (task.kind === 'delete') {
        await api('/events/' + task.event.id, 'DELETE')
        done('Event deleted.')
      } else if (task.kind === 'seats') {
        const seats = Number(value('seats'))
        if (!Number.isSafeInteger(seats) || seats < 1)
          throw new Error('Enter a positive whole number.')
        await api('/events/' + task.event.id + '/add-seats', 'POST', { seats })
        done('Seats added.')
      } else {
        let seats = Number(value('seats_available'))
        if (reviewSeats !== null) {
          seats = reviewSeats
        } else if (task.kind === 'edit') {
          const fresh = (await api<EventData[]>('/events')).find(
            (row) => row.id === task.event.id,
          )
          if (!fresh)
            throw new Error('This event is no longer available to edit.')
          seats = fresh.seats_available
        }
        if (!Number.isSafeInteger(seats) || seats < 0)
          throw new Error('Enter a valid seat count.')
        const datetime = value('event_datetime')
        const payload = {
          event_code: value('event_code'),
          name: value('name'),
          venue: value('venue'),
          category: value('category'),
          event_datetime:
            event && datetime === localInput(event.event_datetime)
              ? event.event_datetime
              : new Date(datetime).toISOString(),
          ticket_price: paise(value('price')),
          seats_available: seats,
        }
        try {
          await api(
            event ? '/events/' + event.id + '?expected_seats_available=' + seats : '/events',
            event ? 'PUT' : 'POST',
            payload,
          )
        } catch (error) {
          if (error instanceof InventoryConflict) setReviewSeats(error.seats)
          throw error
        }
        done(event ? 'Event updated.' : 'Event created.')
      }
    })
  }
  return (
    <Modal title={titles[task.kind]} close={close} busy={action.busy}>
      <form onSubmit={submit} className="stack">
        {task.kind === 'delete' ? (
          <p>Delete {task.event.name}? This action is permanent.</p>
        ) : task.kind === 'seats' ? (
          <>
            <p>
              {task.event.name} · {task.event.seats_available} seats available
            </p>
            <label>
              Additional seats
              <input type="number" name="seats" min="1" step="1" required />
            </label>
          </>
        ) : (
          <div className="fields">
            {(
              [
                ['event_code', 'Event code'],
                ['name', 'Event name'],
                ['venue', 'Venue'],
                ['category', 'Category'],
              ] as const
            ).map(([key, label]) => (
              <label key={key}>
                {label}
                <input name={key} defaultValue={event?.[key]} required />
              </label>
            ))}
            <label>
              Event date and time
              <input
                type="datetime-local"
                name="event_datetime"
                step="1"
                defaultValue={event ? localInput(event.event_datetime) : ''}
                required
              />
            </label>
            <label>
              Ticket price (₹)
              <input
                name="price"
                type="number"
                min="0"
                step="0.01"
                defaultValue={
                  event ? (event.ticket_price / 100).toFixed(2) : ''
                }
                required
              />
            </label>
            <label>
              Available seats
              <input
                name="seats_available"
                type="number"
                min="0"
                step="1"
                value={event ? reviewSeats ?? event.seats_available : undefined}
                readOnly={!!event}
                required
              />
            </label>
          </div>
        )}
        <Notice error={action.error} />
        <button disabled={action.busy}>
          {action.busy
            ? 'Saving…'
            : task.kind === 'edit'
              ? 'Save changes'
              : task.kind === 'delete'
                ? 'Confirm deletion'
                : titles[task.kind]}
        </button>
      </form>
    </Modal>
  )
}
export function Admin() {
  const [search, setSearch] = useState(''),
    [task, setTask] = useState<Task | null>(null),
    [message, setMessage] = useState('')
  const list = useList<EventData>(
    search
      ? '/events/search?' + new URLSearchParams({ name: search })
      : '/events',
  )
  return (
    <>
      <div className="row between">
        <h1>Event management</h1>
        <button onClick={() => setTask({ kind: 'create' })}>
          <Plus />
          Create event
        </button>
      </div>
      <label className="admin-search">
        Search events
        <input
          type="search"
          placeholder="Search by event name"
          value={search}
          onChange={(e) => setSearch(e.target.value)}
        />
      </label>
      {message && (
        <p className="success" role="status">
          {message}
        </p>
      )}
      {list.error ? (
        <>
          <Notice error={list.error} />
          <button onClick={list.refresh}>Retry</button>
        </>
      ) : list.loading ? (
        <p>Loading events…</p>
      ) : (
        <div className="table-wrap">
          <table>
            <caption>Upcoming events</caption>
            <thead>
              <tr>
                {[
                  'Event',
                  'Venue',
                  'Date and time',
                  'Price',
                  'Seats',
                  'Actions',
                ].map((h) => (
                  <th key={h}>{h}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {list.rows.map((event) => (
                <tr key={event.id}>
                  <td>
                    <strong>{event.name}</strong>
                    <small>
                      {event.event_code} · {event.category}
                    </small>
                  </td>
                  <td>{event.venue}</td>
                  <td>{when(event.event_datetime)}</td>
                  <td>{money(event.ticket_price)}</td>
                  <td>{event.seats_available}</td>
                  <td>
                    <div className="row">
                      {(
                        [
                          ['edit', Pencil],
                          ['seats', Armchair],
                          ['delete', Trash2],
                        ] as const
                      ).map(([kind, Icon]) => (
                        <button
                          className="icon"
                          key={kind}
                          aria-label={titles[kind] + ' ' + event.name}
                          title={titles[kind]}
                          onClick={() => setTask({ kind, event })}
                        >
                          <Icon />
                        </button>
                      ))}
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
          {!list.rows.length && (
            <p className="empty">No upcoming events found.</p>
          )}
        </div>
      )}
      {task && (
        <ManageDialog
          task={task}
          close={() => setTask(null)}
          done={(m) => {
            setTask(null)
            setMessage(m)
            list.refresh()
          }}
        />
      )}
    </>
  )
}
