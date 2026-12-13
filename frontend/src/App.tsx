import { NavLink, Navigate, Outlet, Route, Routes } from 'react-router-dom'
import { LogOut } from 'lucide-react'
import { AuthPage, AuthProvider, useAuth } from './Auth'
import { Brand } from './ui'
import { Discovery } from './Discovery'
import { History } from './History'
import { Admin } from './Admin'

function Layout() {
  const { session, save } = useAuth()
  if (!session) return <Navigate to="/login" replace />
  const isAdmin = session.user.role === 'admin'
  return (
    <>
      <header>
        <div className="bar">
          <NavLink to={isAdmin ? '/admin' : '/'} aria-label="Eventora home">
            <Brand />
          </NavLink>
          <nav>
            {isAdmin ? (
              <NavLink to="/admin">Admin Dashboard</NavLink>
            ) : (
              <>
                <NavLink to="/" end>Discover Events</NavLink>
                <NavLink to="/bookings">My Bookings</NavLink>
              </>
            )}
          </nav>
          <div className="row">
            <span className="username">{session.user.name}</span>
            <button
              className="icon"
              aria-label="Log out"
              onClick={() => save(null)}
            >
              <LogOut />
            </button>
          </div>
        </div>
      </header>
      <main className="container">
        <Outlet />
      </main>
    </>
  )
}
function CustomerRoutes() {
  return useAuth().session?.user.role === 'admin' ? <Navigate to="/admin" replace /> : <Outlet />
}

function AdminRoute() {
  return useAuth().session?.user.role === 'admin' ? (
    <Admin />
  ) : (
    <Navigate to="/" replace />
  )
}
export function App() {
  return (
    <AuthProvider>
      <Routes>
        <Route path="/login" element={<AuthPage key="login" />} />
        <Route path="/admin/login" element={<AuthPage admin key="admin-login" />} />
        <Route
          path="/register"
          element={<AuthPage register key="register" />}
        />
        <Route element={<Layout />}>
          <Route element={<CustomerRoutes />}>
            <Route index element={<Discovery />} />
            <Route path="/bookings" element={<History />} />
          </Route>
          <Route path="/admin" element={<AdminRoute />} />
        </Route>
        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </AuthProvider>
  )
}
