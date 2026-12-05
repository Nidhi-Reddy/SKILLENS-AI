import React, { useState } from 'react'
import { ArrowRight, FileSearch, GraduationCap, ShieldCheck, Gauge, UserRound, Building2 } from 'lucide-react'
import { api, ApiError, Session } from '../lib/api'
import { Brand } from '../components/Shell'
import { Field, Spinner, cx } from '../components/ui'

const STEPS = [
  { icon: <FileSearch className="h-4 w-4" aria-hidden />, t: 'Resume in', d: 'Skills are extracted with the exact line that supports each one.' },
  { icon: <Gauge className="h-4 w-4" aria-hidden />, t: 'Gaps made explicit', d: 'Every job requirement is Verified, Supported, Partial or Missing.' },
  { icon: <GraduationCap className="h-4 w-4" aria-hidden />, t: 'Proof through practice', d: 'Leveled assessments turn claims into verified evidence.' },
  { icon: <ShieldCheck className="h-4 w-4" aria-hidden />, t: 'Recruiters see the proof', d: 'Ranking moves with evidence, and shows why.' },
]

export default function Auth({ onSession }: { onSession: (s: Session) => void }) {
  const [mode, setMode] = useState<'login' | 'register'>('login')
  const [role, setRole] = useState<'CANDIDATE' | 'RECRUITER'>('CANDIDATE')
  const [name, setName] = useState(''); const [email, setEmail] = useState(''); const [password, setPassword] = useState(''); const [company, setCompany] = useState('')
  const [busy, setBusy] = useState(false); const [error, setError] = useState<string | null>(null)

  const run = async (fn: () => Promise<Session>) => {
    setBusy(true); setError(null)
    try { onSession(await fn()) } catch (e) { setError(e instanceof ApiError ? e.message : 'Something went wrong. Please try again.') } finally { setBusy(false) }
  }
  const submit = (e: React.FormEvent) => {
    e.preventDefault()
    run(() => mode === 'login' ? api.login(email, password) : api.register({ name, email, password, role, company_name: role === 'RECRUITER' ? company : undefined }))
  }

  return (
    <div className="min-h-screen grid lg:grid-cols-[1.05fr_1fr]">
      <section className="hidden lg:flex flex-col justify-between bg-ink-900 text-white px-14 py-12 relative overflow-hidden">
        <div className="absolute -right-32 -top-32 h-[420px] w-[420px] rounded-full border border-ink-600/60" aria-hidden />
        <div className="absolute -right-12 -top-12 h-[260px] w-[260px] rounded-full border border-ink-600/60" aria-hidden />
        <Brand />
        <div className="relative max-w-lg">
          <h1 className="text-[40px] leading-[1.1] font-extrabold">Hiring decisions that can show their evidence.</h1>
          <p className="text-slate-300 mt-5 text-[17px] leading-relaxed">SkillLens connects the candidate who needs a job with the recruiter who needs proof, in one pipeline that both sides can see.</p>
          <ol className="mt-10 space-y-0">
            {STEPS.map((s, i) => (
              <li key={s.t} className="flex gap-4">
                <div className="flex flex-col items-center">
                  <div className="h-9 w-9 rounded-full bg-brand-600 flex items-center justify-center shrink-0">{s.icon}</div>
                  {i < STEPS.length - 1 && <div className="w-px flex-1 bg-ink-600 my-1 min-h-[26px]" aria-hidden />}
                </div>
                <div className="pb-6"><p className="font-bold">{s.t}</p><p className="text-sm text-slate-400 mt-0.5">{s.d}</p></div>
              </li>
            ))}
          </ol>
        </div>
        <p className="relative text-xs text-slate-400">Impact figures inside the product are simulated estimates, never hiring guarantees.</p>
      </section>

      <section className="flex items-center justify-center px-5 py-10 bg-white">
        <div className="w-full max-w-[420px]">
          <div className="lg:hidden mb-8"><Brand dark={false} /></div>
          <h2 className="text-2xl font-extrabold text-slate-900">{mode === 'login' ? 'Welcome back' : 'Create your account'}</h2>
          <p className="text-sm text-slate-600 mt-1">{mode === 'login' ? 'Sign in to continue to your workspace.' : 'Choose how you will use SkillLens.'}</p>

          {mode === 'login' && (
            <div className="mt-4 flex items-center gap-2 flex-wrap">
              <span className="text-xs text-slate-500 font-medium">Quick select:</span>
              <button
                type="button"
                onClick={() => { setEmail('alex.rivera@example.com'); setPassword('password123'); setError(null) }}
                className={cx('text-xs px-2.5 py-1 rounded-full border transition-all font-medium flex items-center gap-1.5', email === 'alex.rivera@example.com' ? 'border-brand-600 bg-brand-50 text-brand-700 font-bold' : 'border-slate-200 bg-slate-50 text-slate-700 hover:bg-brand-50 hover:text-brand-700')}
              >
                <UserRound className="h-3 w-3" /> Candidate (Alex)
              </button>
              <button
                type="button"
                onClick={() => { setEmail('sarah.recruiter@example.com'); setPassword('password123'); setError(null) }}
                className={cx('text-xs px-2.5 py-1 rounded-full border transition-all font-medium flex items-center gap-1.5', email === 'sarah.recruiter@example.com' ? 'border-brand-600 bg-brand-50 text-brand-700 font-bold' : 'border-slate-200 bg-slate-50 text-slate-700 hover:bg-brand-50 hover:text-brand-700')}
              >
                <Building2 className="h-3 w-3" /> Recruiter (Sarah)
              </button>
            </div>
          )}

          {mode === 'register' && (
            <fieldset className="grid grid-cols-2 gap-3 mt-6">
              <legend className="sr-only">Account type</legend>
              {([['CANDIDATE', 'Candidate', 'Find a job with proof', <UserRound key="u" className="h-5 w-5" aria-hidden />], ['RECRUITER', 'Recruiter', 'Hire with evidence', <Building2 key="b" className="h-5 w-5" aria-hidden />]] as const).map(([v, t, d, i]) => (
                <button type="button" key={v} onClick={() => setRole(v)} aria-pressed={role === v}
                  className={cx('text-left rounded-xl border p-4 transition-colors', role === v ? 'border-brand-600 bg-brand-50 ring-1 ring-brand-600' : 'border-slate-300 hover:bg-slate-50')}>
                  <span className="text-brand-600">{i}</span><p className="font-bold text-slate-900 mt-2">{t}</p><p className="text-xs text-slate-600">{d}</p>
                </button>
              ))}
            </fieldset>
          )}

          <form onSubmit={submit} className="mt-6 space-y-4" noValidate>
            {mode === 'register' && <Field label="Full name" htmlFor="name"><input id="name" className="input" value={name} onChange={e => setName(e.target.value)} autoComplete="name" required /></Field>}
            <Field label="Email" htmlFor="email"><input id="email" type="email" className="input" value={email} onChange={e => setEmail(e.target.value)} autoComplete="email" required /></Field>
            <Field label="Password" htmlFor="password" hint={mode === 'register' ? 'At least 8 characters.' : undefined}>
              <input id="password" type="password" className="input" value={password} onChange={e => setPassword(e.target.value)} autoComplete={mode === 'login' ? 'current-password' : 'new-password'} required />
            </Field>
            {mode === 'register' && role === 'RECRUITER' && <Field label="Company (optional)" htmlFor="company"><input id="company" className="input" value={company} onChange={e => setCompany(e.target.value)} autoComplete="organization" /></Field>}
            {error && <p role="alert" className="text-sm text-rose-800 bg-rose-50 border border-rose-200 rounded-lg px-3 py-2">{error}</p>}
            <button className="btn-primary w-full" disabled={busy || !email || !password || (mode === 'register' && !name)}>{busy ? <Spinner className="h-4 w-4 !text-white" /> : <>{mode === 'login' ? 'Sign in' : 'Create account'}<ArrowRight className="h-4 w-4" aria-hidden /></>}</button>
          </form>

          <p className="text-sm text-slate-600 mt-5 text-center">
            {mode === 'login' ? 'New to SkillLens? ' : 'Already have an account? '}
            <button className="font-bold text-brand-700 hover:underline" onClick={() => { setMode(mode === 'login' ? 'register' : 'login'); setError(null) }}>{mode === 'login' ? 'Create an account' : 'Sign in'}</button>
          </p>

          <div className="mt-8 pt-6 border-t border-slate-200">
            <p className="text-xs font-semibold text-slate-500 uppercase tracking-wider mb-3">Choose login &middot; 1-click demo access</p>
            <div className="grid grid-cols-2 gap-3">
              <button
                type="button"
                className="flex items-center gap-2.5 p-3 rounded-xl border border-slate-200 bg-white hover:border-brand-500 hover:bg-brand-50/50 transition-all text-left group shadow-sm disabled:opacity-50"
                disabled={busy}
                onClick={() => run(() => api.demo('candidate'))}
              >
                <div className="h-8 w-8 rounded-lg bg-brand-100 text-brand-700 flex items-center justify-center shrink-0 group-hover:bg-brand-600 group-hover:text-white transition-colors">
                  <UserRound className="h-4 w-4" />
                </div>
                <div className="min-w-0 flex-1">
                  <p className="text-xs font-bold text-slate-900 group-hover:text-brand-900">Candidate Login</p>
                  <p className="text-[11px] text-slate-500 truncate">Alex Rivera</p>
                </div>
              </button>
              <button
                type="button"
                className="flex items-center gap-2.5 p-3 rounded-xl border border-slate-200 bg-white hover:border-brand-500 hover:bg-brand-50/50 transition-all text-left group shadow-sm disabled:opacity-50"
                disabled={busy}
                onClick={() => run(() => api.demo('recruiter'))}
              >
                <div className="h-8 w-8 rounded-lg bg-emerald-100 text-emerald-700 flex items-center justify-center shrink-0 group-hover:bg-emerald-600 group-hover:text-white transition-colors">
                  <Building2 className="h-4 w-4" />
                </div>
                <div className="min-w-0 flex-1">
                  <p className="text-xs font-bold text-slate-900 group-hover:text-emerald-900">Recruiter Login</p>
                  <p className="text-[11px] text-slate-500 truncate">Sarah Jenkins</p>
                </div>
              </button>
            </div>
          </div>
        </div>
      </section>
    </div>
  )
}
