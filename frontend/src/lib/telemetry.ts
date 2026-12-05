/**
 * Lightweight UX telemetry for the Quality Lab.
 * Records page views (with dwell time), clicks (label only, never typed text), rage clicks, API errors and timed tasks.
 * No keystrokes or form values are ever captured.
 */
export interface UxEvent { type: string; page?: string; target?: string; duration_ms?: number; success?: boolean; meta?: Record<string, unknown> }

const sessionId = (() => {
  let s = sessionStorage.getItem('sl_session')
  if (!s) { s = 's_' + Math.random().toString(36).slice(2, 10) + Date.now().toString(36); sessionStorage.setItem('sl_session', s) }
  return s
})()

let queue: UxEvent[] = []
let sender: ((sid: string, ev: UxEvent[]) => Promise<unknown>) | null = null
let currentPage = '/'
let pageEntered = performance.now()
const tasks = new Map<string, number>()
let enabled = localStorage.getItem('sl_telemetry') !== 'off' && window.self === window.top  // audit iframes never report

export const telemetryEnabled = () => enabled
export const setTelemetryEnabled = (v: boolean) => { enabled = v; localStorage.setItem('sl_telemetry', v ? 'on' : 'off') }
export const setSender = (fn: typeof sender) => { sender = fn }

export function track(type: string, e: Omit<UxEvent, 'type'> = {}) {
  if (!enabled) return
  queue.push({ type, page: currentPage, ...e })
  if (queue.length >= 25) void flush()
}

export async function flush() {
  if (!sender || queue.length === 0 || !localStorage.getItem('sl_token')) return
  const batch = queue.splice(0, 100)
  try { await sender(sessionId, batch) } catch { /* telemetry must never break the app */ }
}

export function pageView(path: string) {
  const now = performance.now()
  if (currentPage) track('page_view', { page: currentPage, duration_ms: Math.round(now - pageEntered) })
  currentPage = path.split('?')[0]
  pageEntered = now
}

export function taskStart(name: string) { tasks.set(name, performance.now()); track('task_start', { target: name }) }
export function taskEnd(name: string, success: boolean) {
  const t0 = tasks.get(name)
  track('task_end', { target: name, success, duration_ms: t0 ? Math.round(performance.now() - t0) : undefined })
  tasks.delete(name)
}

let clicks: { t: number; x: number; y: number }[] = []
function onClick(ev: MouseEvent) {
  const el = (ev.target as HTMLElement | null)?.closest('button, a, [role=button], input, select, label, summary') as HTMLElement | null
  const label = el ? (el.getAttribute('aria-label') || el.textContent || el.getAttribute('name') || el.tagName).trim().slice(0, 60) : (ev.target as HTMLElement)?.tagName
  const now = performance.now()
  clicks = clicks.filter(c => now - c.t < 700 && Math.hypot(c.x - ev.clientX, c.y - ev.clientY) < 30)
  clicks.push({ t: now, x: ev.clientX, y: ev.clientY })
  const rage = clicks.length >= 3
  track('click', { target: label, meta: rage ? { rage: true } : undefined })
  if (rage) clicks = []
}

export function startTelemetry() {
  document.addEventListener('click', onClick, true)
  window.addEventListener('error', e => track('error', { target: String(e.message).slice(0, 100) }))
  window.addEventListener('unhandledrejection', () => track('error', { target: 'unhandled promise rejection' }))
  window.addEventListener('pagehide', () => { track('page_view', { page: currentPage, duration_ms: Math.round(performance.now() - pageEntered) }); void flush() })
  setInterval(() => void flush(), 6000)
}
