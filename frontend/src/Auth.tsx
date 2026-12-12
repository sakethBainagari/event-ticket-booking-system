import {
  createContext,
  useContext,
  useEffect,
  useState,
  type FormEvent,
  type ReactNode,
} from 'react'
import { Link, Navigate, useLocation, useNavigate } from 'react-router-dom'
import { Eye, EyeOff } from 'lucide-react'
import { api, expiry, key, readSession, type Session } from './api'
import { Brand, Notice, Poster, useAction } from './ui'

const Auth = createContext<{
  session: Session | null
  save: (s: Session | null) => void
}>({ session: null, save: () => {} })
export const useAuth = () => useContext(Auth)
export function AuthProvider({ children }: { children: ReactNode }) {
  const [session, setSession] = useState(readSession)
  function save(value: Session | null) {
    if (value) sessionStorage.setItem(key, JSON.stringify(value))
    else sessionStorage.removeItem(key)
    setSession(value)
  }
  useEffect(() => {
    if (!session) return
    const expire = () => save(null)
    const timer = setTimeout(expire, Math.max(0, expiry(session) - Date.now()))
    window.addEventListener('eventora:expired', expire)
    return () => {
      clearTimeout(timer)
      window.removeEventListener('eventora:expired', expire)
    }
  }, [session])
  return <Auth.Provider value={{ session, save }}>{children}</Auth.Provider>
}
export function AuthPage({ register = false }: { register?: boolean }) {
  const auth = useAuth(),
    navigate = useNavigate(),
    location = useLocation()
  const [visible, setVisible] = useState(false)
  const action = useAction()
  if (auth.session) return <Navigate to="/" replace />
  function submit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault()
    const fields = new FormData(e.currentTarget)
    const email = String(fields.get('email')).trim(),
      password = String(fields.get('password'))
    void action.run(async () => {
      if (register) {
        if (password !== fields.get('confirm'))
          throw new Error('Passwords must match.')
        const name = String(fields.get('name')).trim()
        if (!name || !password.trim())
          throw new Error('Enter your name and password.')
        await api('/auth/register', 'POST', { name, email, password })
        navigate('/login', { state: { registered: true }, replace: true })
      } else {
        auth.save(
          await api<Session>('/auth/login', 'POST', { email, password }),
        )
        navigate('/', { replace: true })
      }
    })
  }
  return (
    <main className="auth-wrap">
      <section className="auth-art">
        <h1>
          <Brand />
        </h1>
        <div>
          <Poster category="music" />
          <p>Discover. Book. Experience.</p>
        </div>
      </section>
      <section className="auth-form">
        <h2>{register ? 'Create an account' : 'Welcome back'}</h2>
        <p>
          {register
            ? 'Find your next live experience.'
            : 'Log in to discover events and manage your tickets.'}
        </p>
        {location.state?.registered && (
          <p className="success" role="status">
            Account created. Log in to continue.
          </p>
        )}
        <form onSubmit={submit} className="stack">
          {register && (
            <label>
              Full name
              <input name="name" autoComplete="name" required maxLength={200} />
            </label>
          )}
          <label>
            Email
            <input name="email" type="email" autoComplete="email" required />
          </label>
          <div className="password">
            <label>
              Password
              <input
                name="password"
                type={visible ? 'text' : 'password'}
                required
                minLength={register ? 15 : 1}
                maxLength={register ? 128 : undefined}
                autoComplete={register ? 'new-password' : 'current-password'}
              />
            </label>
            <button
              className="icon"
              type="button"
              aria-label={visible ? 'Hide password' : 'Show password'}
              onClick={() => setVisible(!visible)}
            >
              {visible ? <EyeOff /> : <Eye />}
            </button>
          </div>
          {register && (
            <>
              <small>Use 15 to 128 characters.</small>
              <label>
                Confirm password
                <input
                  type={visible ? 'text' : 'password'}
                  name="confirm"
                  required
                  autoComplete="new-password"
                />
              </label>
            </>
          )}
          <Notice error={action.error} />
          <button disabled={action.busy}>
            {action.busy
              ? 'Please wait…'
              : register
                ? 'Create account'
                : 'Log in'}
          </button>
        </form>
        <p>
          {register ? 'Already have an account?' : 'New to Eventora?'}{' '}
          <Link to={register ? '/login' : '/register'}>
            {register ? 'Log in' : 'Create an account'}
          </Link>
        </p>
      </section>
    </main>
  )
}
