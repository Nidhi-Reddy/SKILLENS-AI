import React, { createContext, useCallback, useContext, useEffect, useRef, useState } from 'react'
import { CheckCircle2, AlertCircle, CircleDashed, XCircle, Loader2, ShieldCheck, X, Info, Sparkles } from 'lucide-react'

export const cx = (...a: (string | false | null | undefined)[]) => a.filter(Boolean).join(' ')
export const pct = (v: number | null | undefined) => (v == null ? '–' : `${Math.round(v * 100)}%`)
export const fmtDate = (s?: string | null) => (s ? new Date(s).toLocaleDateString(undefined, { day: 'numeric', month: 'short', year: 'numeric' }) : '–')

// ---------- async hook ----------
export function useAsync<T>(fn: () => Promise<T>, deps: unknown[] = []) {
  const [data, setData] = useState<T | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [loading, setLoading] = useState(true)
  const alive = useRef(true)
  const run = useCallback(() => {
    setLoading(true); setError(null)
    fn().then(d => { if (alive.current) { setData(d); setLoading(false) } })
      .catch(e => { if (alive.current) { setError(e?.message || 'Something went wrong'); setLoading(false) } })
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, deps)
  useEffect(() => { alive.current = true; run(); return () => { alive.current = false } }, [run])
  return { data, error, loading, reload: run, setData }
}

// ---------- toasts ----------
type Toast = { id: number; tone: 'success' | 'error' | 'info'; text: string }
const ToastCtx = createContext<{ push: (tone: Toast['tone'], text: string) => void }>({ push: () => {} })
export const useToast = () => useContext(ToastCtx)
export function ToastProvider({ children }: { children: React.ReactNode }) {
  const [items, setItems] = useState<Toast[]>([])
  const push = useCallback((tone: Toast['tone'], text: string) => {
    const id = Date.now() + Math.random()
    setItems(p => [...p, { id, tone, text }])
    setTimeout(() => setItems(p => p.filter(t => t.id !== id)), 4500)
  }, [])
  return (
    <ToastCtx.Provider value={{ push }}>
      {children}
      <div className="fixed bottom-4 right-4 z-[60] flex flex-col gap-2 w-[min(92vw,380px)]" role="status" aria-live="polite">
        {items.map(t => (
          <div key={t.id} className={cx('pop-in flex items-start gap-3 rounded-lg border px-4 py-3 text-sm shadow-pop bg-white',
            t.tone === 'success' && 'border-emerald-200', t.tone === 'error' && 'border-rose-200', t.tone === 'info' && 'border-slate-200')}>
            {t.tone === 'success' ? <CheckCircle2 className="h-5 w-5 text-emerald-600 shrink-0" aria-hidden /> : t.tone === 'error' ? <XCircle className="h-5 w-5 text-rose-600 shrink-0" aria-hidden /> : <Info className="h-5 w-5 text-brand-600 shrink-0" aria-hidden />}
            <span className="text-slate-800">{t.text}</span>
          </div>
        ))}
      </div>
    </ToastCtx.Provider>
  )
}

// ---------- primitives ----------
export const Spinner = ({ className = 'h-5 w-5' }: { className?: string }) => <Loader2 className={cx('animate-spin text-brand-600', className)} aria-label="Loading" />
export const Skeleton = ({ className = 'h-6 w-full' }: { className?: string }) => <div className={cx('skeleton', className)} aria-hidden />

export function PageHeader({ title, subtitle, actions }: { title: string; subtitle?: React.ReactNode; actions?: React.ReactNode }) {
  return (
    <div className="flex flex-wrap items-start justify-between gap-4 mb-6">
      <div className="min-w-0">
        <h1 className="text-2xl font-extrabold text-slate-900">{title}</h1>
        {subtitle && <p className="text-sm text-slate-600 mt-1 max-w-2xl">{subtitle}</p>}
      </div>
      {actions && <div className="flex items-center gap-2 flex-wrap">{actions}</div>}
    </div>
  )
}

export const Card = ({ children, className = '', pad = true }: { children: React.ReactNode; className?: string; pad?: boolean }) => (
  <section className={cx('card', pad && 'p-5', className)}>{children}</section>
)
export const CardTitle = ({ children, right, icon }: { children: React.ReactNode; right?: React.ReactNode; icon?: React.ReactNode }) => (
  <div className="flex items-center justify-between gap-3 mb-4">
    <h2 className="flex items-center gap-2 text-base font-bold text-slate-900">{icon}{children}</h2>
    {right}
  </div>
)

type Tone = 'neutral' | 'brand' | 'green' | 'amber' | 'rose' | 'sky'
const TONES: Record<Tone, string> = {
  neutral: 'bg-slate-100 text-slate-700 border-slate-200', brand: 'bg-brand-50 text-brand-700 border-brand-100', green: 'bg-emerald-50 text-emerald-800 border-emerald-200',
  amber: 'bg-amber-50 text-amber-800 border-amber-200', rose: 'bg-rose-50 text-rose-800 border-rose-200', sky: 'bg-sky-50 text-sky-800 border-sky-200',
}
export const Badge = ({ tone = 'neutral', children, className = '' }: { tone?: Tone; children: React.ReactNode; className?: string }) => (
  <span className={cx('inline-flex items-center gap-1 rounded-md border px-2 py-0.5 text-xs font-semibold whitespace-nowrap', TONES[tone], className)}>{children}</span>
)

const STATUS: Record<string, { label: string; tone: Tone; icon: React.ReactNode; hint: string }> = {
  VERIFIED: { label: 'Verified', tone: 'green', icon: <ShieldCheck className="h-3.5 w-3.5" aria-hidden />, hint: 'Confirmed by an assessment' },
  SUPPORTED: { label: 'Supported', tone: 'sky', icon: <CheckCircle2 className="h-3.5 w-3.5" aria-hidden />, hint: 'Backed by resume evidence' },
  PARTIAL: { label: 'Partial', tone: 'amber', icon: <CircleDashed className="h-3.5 w-3.5" aria-hidden />, hint: 'Evidence is thin' },
  INSUFFICIENT: { label: 'Insufficient', tone: 'amber', icon: <AlertCircle className="h-3.5 w-3.5" aria-hidden />, hint: 'Not enough evidence' },
  MISSING: { label: 'Missing', tone: 'rose', icon: <XCircle className="h-3.5 w-3.5" aria-hidden />, hint: 'Not found' },
  UNVERIFIED: { label: 'Unverified', tone: 'neutral', icon: <CircleDashed className="h-3.5 w-3.5" aria-hidden />, hint: 'Claimed on the resume' },
  CONTRADICTED: { label: 'Contradicted', tone: 'rose', icon: <AlertCircle className="h-3.5 w-3.5" aria-hidden />, hint: 'An assessment did not support the claim' },
}
export const StatusPill = ({ status }: { status: string }) => {
  const s = STATUS[status] || STATUS.UNVERIFIED
  return <Badge tone={s.tone}><span title={s.hint} className="inline-flex items-center gap-1">{s.icon}{s.label}</span></Badge>
}

const SOURCE: Record<string, string> = { RESUME_TEXT: 'Resume', PROJECT: 'Project', EXPERIENCE: 'Experience', CERTIFICATION: 'Certification', EDUCATION: 'Education', LEARNING_ASSESSMENT: 'Assessment', INTERVIEW: 'Interview', SELF_DECLARED: 'Self-declared', INFERRED: 'Inferred' }
export const SourceTag = ({ type }: { type: string }) => <Badge tone={type === 'LEARNING_ASSESSMENT' || type === 'INTERVIEW' ? 'green' : type === 'SELF_DECLARED' ? 'neutral' : 'brand'}>{SOURCE[type] || type}</Badge>

export function Ring({ value, size = 132, stroke = 12, label, sub, tone = 'brand' }: { value: number; size?: number; stroke?: number; label?: string; sub?: string; tone?: 'brand' | 'green' | 'amber' | 'rose' }) {
  const r = (size - stroke) / 2, c = 2 * Math.PI * r, v = Math.max(0, Math.min(100, value))
  const color = { brand: '#5B3DE0', green: '#059669', amber: '#D97706', rose: '#E11D48' }[tone]
  return (
    <div className="relative shrink-0" style={{ width: size, height: size }} role="img" aria-label={`${label ?? 'Score'}: ${Math.round(v)} percent`}>
      <svg width={size} height={size} className="-rotate-90">
        <circle cx={size / 2} cy={size / 2} r={r} fill="none" stroke="#EAECF4" strokeWidth={stroke} />
        <circle cx={size / 2} cy={size / 2} r={r} fill="none" stroke={color} strokeWidth={stroke} strokeLinecap="round" strokeDasharray={c} strokeDashoffset={c * (1 - v / 100)} style={{ transition: 'stroke-dashoffset .6s ease' }} />
      </svg>
      <div className="absolute inset-0 flex flex-col items-center justify-center">
        <span className="text-3xl font-extrabold text-slate-900 leading-none">{Math.round(v)}<span className="text-base font-bold">%</span></span>
        {sub && <span className="text-[11px] font-semibold text-slate-600 mt-1">{sub}</span>}
      </div>
    </div>
  )
}

export const Bar = ({ value, tone = 'brand', className = '' }: { value: number; tone?: 'brand' | 'green' | 'amber' | 'rose' | 'slate'; className?: string }) => {
  const c = { brand: 'bg-brand-600', green: 'bg-emerald-600', amber: 'bg-amber-500', rose: 'bg-rose-500', slate: 'bg-slate-400' }[tone]
  return <div className={cx('h-2 rounded-full bg-slate-100 overflow-hidden', className)} role="progressbar" aria-valuenow={Math.round(value)} aria-valuemin={0} aria-valuemax={100}><div className={cx('h-full rounded-full transition-all', c)} style={{ width: `${Math.max(2, Math.min(100, value))}%` }} /></div>
}

export const Stat = ({ label, value, hint, icon, tone = 'brand' }: { label: string; value: React.ReactNode; hint?: string; icon?: React.ReactNode; tone?: 'brand' | 'green' | 'amber' | 'sky' }) => {
  const bg = { brand: 'bg-brand-50 text-brand-600', green: 'bg-emerald-50 text-emerald-600', amber: 'bg-amber-50 text-amber-600', sky: 'bg-sky-50 text-sky-600' }[tone]
  return (
    <div className="card p-5 flex items-start justify-between gap-3">
      <div className="min-w-0"><p className="text-sm font-medium text-slate-600">{label}</p><p className="text-3xl font-extrabold text-slate-900 mt-1">{value}</p>{hint && <p className="text-xs text-slate-600 mt-1">{hint}</p>}</div>
      {icon && <div className={cx('h-10 w-10 rounded-lg flex items-center justify-center shrink-0', bg)}>{icon}</div>}
    </div>
  )
}

export const Empty = ({ icon, title, body, action }: { icon?: React.ReactNode; title: string; body?: string; action?: React.ReactNode }) => (
  <div className="flex flex-col items-center text-center py-12 px-6">
    <div className="h-12 w-12 rounded-xl bg-brand-50 text-brand-600 flex items-center justify-center mb-4">{icon ?? <Sparkles className="h-6 w-6" aria-hidden />}</div>
    <h3 className="font-bold text-slate-900">{title}</h3>
    {body && <p className="text-sm text-slate-600 mt-1 max-w-sm">{body}</p>}
    {action && <div className="mt-4">{action}</div>}
  </div>
)

export const ErrorNote = ({ error, onRetry }: { error: string | null; onRetry?: () => void }) => error ? (
  <div role="alert" className="flex items-start gap-3 rounded-lg border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-900">
    <AlertCircle className="h-5 w-5 shrink-0 mt-0.5" aria-hidden /><div className="flex-1">{error}</div>
    {onRetry && <button className="font-semibold underline" onClick={onRetry}>Retry</button>}
  </div>
) : null

export const Field = ({ label, hint, children, htmlFor }: { label: string; hint?: string; children: React.ReactNode; htmlFor?: string }) => (
  <div><label className="label" htmlFor={htmlFor}>{label}</label>{children}{hint && <p className="text-xs text-slate-600 mt-1.5">{hint}</p>}</div>
)

export function Tabs<T extends string>({ tabs, value, onChange, label }: { tabs: { id: T; label: string; count?: number }[]; value: T; onChange: (v: T) => void; label: string }) {
  return (
    <div role="tablist" aria-label={label} className="inline-flex flex-wrap gap-1 p-1 rounded-lg bg-slate-100">
      {tabs.map(t => (
        <button key={t.id} role="tab" aria-selected={value === t.id} onClick={() => onChange(t.id)}
          className={cx('px-3.5 min-h-[34px] rounded-md text-sm font-semibold transition-colors', value === t.id ? 'bg-white text-slate-900 shadow-card' : 'text-slate-600 hover:text-slate-900')}>
          {t.label}{t.count !== undefined && <span className="ml-1.5 text-xs text-slate-500">{t.count}</span>}
        </button>
      ))}
    </div>
  )
}

export function Modal({ open, onClose, title, children, wide = false }: { open: boolean; onClose: () => void; title: string; children: React.ReactNode; wide?: boolean }) {
  const ref = useRef<HTMLDivElement>(null)
  // Keep the latest onClose without making it an effect dependency. Parents usually pass a new inline function on every
  // render; depending on it re-ran the focus logic after every keystroke and pulled focus back to the first field.
  const closeRef = useRef(onClose)
  closeRef.current = onClose
  useEffect(() => {
    if (!open) return
    const prev = document.activeElement as HTMLElement | null
    const onKey = (e: KeyboardEvent) => { if (e.key === 'Escape') closeRef.current() }
    document.addEventListener('keydown', onKey)
    const t = setTimeout(() => {
      const box = ref.current
      if (box && !box.contains(document.activeElement)) box.querySelector<HTMLElement>('input, select, textarea, button')?.focus()
    }, 30)
    return () => { clearTimeout(t); document.removeEventListener('keydown', onKey); prev?.focus() }
  }, [open])
  if (!open) return null
  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-ink-950/50" onMouseDown={e => { if (e.target === e.currentTarget) onClose() }}>
      <div ref={ref} role="dialog" aria-modal="true" aria-label={title} className={cx('pop-in bg-white rounded-2xl shadow-pop w-full max-h-[90vh] overflow-auto', wide ? 'max-w-3xl' : 'max-w-lg')}>
        <div className="flex items-center justify-between px-6 py-4 border-b border-slate-200 sticky top-0 bg-white">
          <h2 className="font-bold text-lg text-slate-900">{title}</h2>
          <button className="btn-ghost btn-sm !px-2" onClick={onClose} aria-label="Close dialog"><X className="h-4 w-4" aria-hidden /></button>
        </div>
        <div className="p-6">{children}</div>
      </div>
    </div>
  )
}

export const Avatar = ({ name, size = 36 }: { name: string; size?: number }) => {
  const ini = name.split(/\s+/).filter(Boolean).slice(0, 2).map(w => w[0]?.toUpperCase()).join('')
  return <div className="rounded-full bg-brand-100 text-brand-700 font-bold flex items-center justify-center shrink-0" style={{ width: size, height: size, fontSize: size * 0.38 }} aria-hidden>{ini || '?'}</div>
}

export const Chip = ({ children, active, onClick, onRemove }: { children: React.ReactNode; active?: boolean; onClick?: () => void; onRemove?: () => void }) => (
  <span className={cx('inline-flex items-center gap-1 rounded-full border text-sm font-medium', active ? 'bg-brand-600 border-brand-600 text-white' : 'bg-white border-slate-300 text-slate-700')}>
    <button onClick={onClick} className="pl-3 pr-3 min-h-[32px] rounded-full" aria-pressed={active}>{children}</button>
    {onRemove && <button onClick={onRemove} className="pr-2 -ml-1" aria-label="Remove"><X className="h-3.5 w-3.5" aria-hidden /></button>}
  </span>
)
