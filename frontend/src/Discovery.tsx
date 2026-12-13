import { useState, type FormEvent } from 'react'
import { Link } from 'react-router-dom'
import { CalendarDays, MapPin, Search, SlidersHorizontal } from 'lucide-react'
import { api, money, paise, useList, useNow, when, type EventData } from './api'
import { Modal, Notice, Poster, useAction } from './ui'

function SearchForm({ apply }: { apply: (value: string) => void }) {
  const [hasDraft, setHasDraft] = useState(false)
  const [hasApplied, setHasApplied] = useState(false)
  const [expanded, setExpanded] = useState(false),
    [error, setError] = useState('')
  function submit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault()
    const query = new URLSearchParams()
    try {
      for (const [key, raw] of new FormData(e.currentTarget)) {
        const value = String(raw).trim()
        if (value)
          query.set(key, key.endsWith('_price') ? String(paise(value)) : value)
      }
      setError('')
      setHasApplied(query.size > 0)
      apply(query.toString())
    } catch (e) {
      setError((e as Error).message)
    }
  }
  return (
    <form
      className="searchbox"
      onSubmit={submit}
      onChange={e => setHasDraft(Array.from(new FormData(e.currentTarget).values()).some(v => String(v).trim()))}
      onReset={() => {
        apply('')
        setHasDraft(false)
        setHasApplied(false)
        setError('')
      }}
    >
      <div className="searchline">
        <Search />
        <input
          aria-label="Event name"
          name="name"
          placeholder="Search events by name"
        />
        <button
          type="button"
          className="soft"
          aria-expanded={expanded}
          onClick={() => setExpanded(!expanded)}
        >
          <SlidersHorizontal /> Filters
        </button>
        <button>Search</button>
      </div>
      <div hidden={!expanded}>
        <div className="fields filters">
          {[
            ['Venue', 'venue', 'text'],
            ['Category', 'category', 'text'],
            ['Start date', 'start_date', 'date'],
            ['End date', 'end_date', 'date'],
            ['Minimum price (₹)', 'min_price', 'number'],
            ['Maximum price (₹)', 'max_price', 'number'],
          ].map(([label, name, type]) => (
            <label key={name}>
              {label}
              <input
                name={name}
                type={type}
                min={type === 'number' ? 0 : undefined}
                step={type === 'number' ? '0.01' : undefined}
              />
            </label>
          ))}
        </div>
      </div>
      {(hasDraft || hasApplied) && <button className="text-btn" type="reset">
        Clear filters
      </button>}
      <Notice error={error} />
    </form>
  )
}
function BookingDialog({
  event,
  close,
  done,
  refresh,
}: {
  event: EventData
  close: () => void
  done: () => void
  refresh: () => void
}) {
  const [quantity, setQuantity] = useState('1'),
    action = useAction(),
    now = useNow()
  const tickets = Number(quantity),
    valid =
      Number.isSafeInteger(tickets) &&
      tickets > 0 &&
      tickets <= event.seats_available &&
      Date.parse(event.event_datetime) > now
  return (
    <Modal title="Book tickets" close={close} busy={action.busy}>
      <h3>{event.name}</h3>
      <p>
        {when(event.event_datetime)} · {event.venue}
      </p>
      <p>
        {event.seats_available} seats available · {money(event.ticket_price)}{' '}
        per ticket
      </p>
      <label>
        Ticket quantity
        <input
          type="number"
          min="1"
          max={event.seats_available}
          step="1"
          value={quantity}
          onChange={(e) => setQuantity(e.target.value)}
        />
      </label>
      <div className="total">
        <span>Total</span>
        <strong>{valid ? money(tickets * event.ticket_price) : '—'}</strong>
      </div>
      <Notice error={action.error} />
      <button
        disabled={!valid || action.busy}
        onClick={() =>
          action.run(async () => {
            try {
              await api('/events/' + event.id + '/book', 'POST', { tickets })
              done()
            } catch (error) {
              refresh()
              throw error
            }
          })
        }
      >
        {action.busy ? 'Booking…' : 'Confirm booking'}
      </button>
    </Modal>
  )
}
export function Discovery() {
  const [query, setQuery] = useState(''),
    [selected, select] = useState<EventData | null>(null),
    [success, setSuccess] = useState(false)
  const list = useList<EventData>(
      query ? '/events/search?' + query : '/events',
    ),
    now = useNow()
  return (
    <>
      <section className="hero">
        <div>
          <p className="eyebrow">Discover. Book. Experience.</p>
          <h1>Find your next live experience.</h1>
          <p>Explore upcoming events and reserve your place.</p>
        </div>
        <Poster category="music" />
      </section>
      <SearchForm apply={setQuery} />
      {success && (
        <p role="status" className="success">
          Booking confirmed. <Link to="/bookings">View My Bookings</Link>
        </p>
      )}
      <h2>{query ? 'Search results' : 'Upcoming events'}</h2>
      {list.loading ? (
        <div aria-label="Loading events" role="status" className="skeleton">
          Loading events…
        </div>
      ) : list.error ? (
        <>
          <Notice error={list.error} />
          <button onClick={list.refresh}>Retry</button>
        </>
      ) : !list.rows.length ? (
        <p className="empty">No upcoming events found.</p>
      ) : (
        <div className="cards">
          {list.rows.map((event) => {
            const started = Date.parse(event.event_datetime) <= now
            return (
              <article className="card" key={event.id}>
                <Poster category={event.category} />
                <div className="card-body">
                  <span className="pill">{event.category}</span>
                  <h3>{event.name}</h3>
                  <p>
                    <CalendarDays />
                    {when(event.event_datetime)}
                  </p>
                  <p>
                    <MapPin />
                    {event.venue}
                  </p>
                  <div className="row between price">
                    <strong>{money(event.ticket_price)}</strong>
                    <small>{event.seats_available} seats available</small>
                  </div>
                  <button
                    disabled={started || event.seats_available === 0}
                    onClick={() => {
                      select(event)
                      setSuccess(false)
                    }}
                  >
                    {started
                      ? 'Event started'
                      : event.seats_available === 0
                        ? 'Sold out'
                        : 'Book tickets'}
                  </button>
                </div>
              </article>
            )
          })}
        </div>
      )}
      {selected && (
        <BookingDialog
          event={list.rows.find((e) => e.id === selected.id) ?? selected}
          close={() => select(null)}
          refresh={list.refresh}
          done={() => {
            select(null)
            setSuccess(true)
            list.refresh()
          }}
        />
      )}
    </>
  )
}
