import { useEffect, useId, useRef, useState, type ReactNode } from 'react'
import { X, Ticket } from 'lucide-react'

export function Brand() {
  return (
    <span className="brand">
      <span className="mark">
        <Ticket aria-hidden="true" />
      </span>
      Eventora
    </span>
  )
}
export function Modal({
  title,
  close,
  children,
  busy = false,
}: {
  title: string
  close: () => void
  children: ReactNode
  busy?: boolean
}) {
  const ref = useRef<HTMLDialogElement>(null)
  const id = useId()
  useEffect(() => {
    const dialog = ref.current!
    const previous = document.activeElement as HTMLElement | null
    if (dialog.showModal) dialog.showModal()
    else dialog.setAttribute('open', '')
    return () => {
      dialog.close?.()
      previous?.focus()
    }
  }, [])
  return (
    <dialog
      ref={ref}
      aria-labelledby={id}
      onCancel={(e) => {
        e.preventDefault()
        if (!busy) close()
      }}
    >
      <div className="row between">
        <h2 id={id}>{title}</h2>
        <button
          disabled={busy}
          className="icon"
          onClick={close}
          aria-label="Close dialog"
        >
          <X />
        </button>
      </div>
      {children}
    </dialog>
  )
}
export function useAction() {
  const lock = useRef(false)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  async function run(action: () => Promise<void>) {
    if (lock.current) return
    lock.current = true
    setBusy(true)
    setError('')
    try {
      await action()
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Please try again.')
    } finally {
      lock.current = false
      setBusy(false)
    }
  }
  return { run, busy, error }
}
export function Notice({ error }: { error: string }) {
  return error ? (
    <p className="error" role="alert">
      {error}
    </p>
  ) : null
}
export function Poster({ category }: { category: string }) {
  const theme = /music|concert|jazz/i.test(category)
    ? 'sound'
    : /sport|run/i.test(category)
      ? 'sport'
      : /art|theat/i.test(category)
        ? 'art'
        : 'scene'
  return (
    <div className={'poster ' + theme} aria-hidden="true">
      <i />
      <i />
      <i />
      <i />
      <i />
    </div>
  )
}
