import { Ticket } from 'lucide-react'
import { Route, Routes } from 'react-router-dom'

export function App() {
  return (
    <Routes>
      <Route path="/" element={
        <main className="mx-auto max-w-5xl px-6 py-12 text-slate-900">
          <h1 className="flex items-center gap-3 text-3xl font-bold tracking-tight">
            <Ticket aria-hidden="true" className="text-indigo-700" />
            Eventora
          </h1>
          <p className="mt-3 text-slate-600">Discover. Book. Experience.</p>
        </main>
      } />
    </Routes>
  )
}
