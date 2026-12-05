/** In-browser accessibility + performance audit of the page the user is currently looking at. */
export interface AuditIssue { rule: string; severity: 'high' | 'medium' | 'low'; element: string; detail: string }
export interface AuditResult {
  score: number; issues: AuditIssue[]; checked: Record<string, number>
  perf: { ttfb?: number; fcp?: number; lcp?: number; cls?: number; dcl?: number; load?: number; resources?: number; transferKb?: number }
}

const desc = (el: Element) => {
  const id = el.id ? `#${el.id}` : ''
  const cls = typeof (el as HTMLElement).className === 'string' && (el as HTMLElement).className ? '.' + (el as HTMLElement).className.split(/\s+/).slice(0, 2).join('.') : ''
  const txt = (el.textContent || '').trim().replace(/\s+/g, ' ').slice(0, 30)
  return `<${el.tagName.toLowerCase()}${id}${cls}>${txt ? ' "' + txt + '"' : ''}`
}

function parseRgb(s: string): [number, number, number, number] | null {
  const m = s.match(/rgba?\(([^)]+)\)/)
  if (!m) return null
  const p = m[1].split(/[,\s/]+/).filter(Boolean).map(Number)
  if (p.length < 3 || p.some(isNaN)) return null
  return [p[0], p[1], p[2], p.length > 3 ? p[3] : 1]
}
const lum = (r: number, g: number, b: number) => {
  const f = (v: number) => { v /= 255; return v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4) }
  return 0.2126 * f(r) + 0.7152 * f(g) + 0.0722 * f(b)
}
function effectiveBg(el: Element): [number, number, number] {
  let cur: Element | null = el
  const win = el.ownerDocument.defaultView!
  while (cur) {
    const c = parseRgb(win.getComputedStyle(cur).backgroundColor)
    if (c && c[3] > 0.95) return [c[0], c[1], c[2]]
    cur = cur.parentElement
  }
  return [255, 255, 255]
}
export const contrast = (fg: [number, number, number], bg: [number, number, number]) => {
  const a = lum(...fg), b = lum(...bg)
  return (Math.max(a, b) + 0.05) / (Math.min(a, b) + 0.05)
}

let lcp = 0, cls = 0, observing = false
;(window as any).__sl_vitals = () => ({ lcp, cls })
export function observeVitals() {
  if (observing || typeof PerformanceObserver === 'undefined') return
  observing = true
  try { new PerformanceObserver(l => { const e = l.getEntries(); lcp = e[e.length - 1].startTime }).observe({ type: 'largest-contentful-paint', buffered: true }) } catch { /* unsupported */ }
  try { new PerformanceObserver(l => { for (const e of l.getEntries() as any[]) if (!e.hadRecentInput) cls += e.value }).observe({ type: 'layout-shift', buffered: true }) } catch { /* unsupported */ }
}

export function runAudit(root: HTMLElement = document.body): AuditResult {
  const doc = root.ownerDocument
  const win = doc.defaultView!
  const issues: AuditIssue[] = []
  const checked: Record<string, number> = {}
  const add = (rule: string, severity: AuditIssue['severity'], el: Element, detail: string) => issues.push({ rule, severity, element: desc(el), detail })

  const imgs = Array.from(root.querySelectorAll('img'))
  checked.images = imgs.length
  imgs.filter(i => !i.hasAttribute('alt')).forEach(i => add('Images need alt text', 'high', i, 'Missing alt attribute'))

  const interactive = Array.from(root.querySelectorAll('a[href], button, [role=button], input, select, textarea')).filter(e => (e as HTMLElement).offsetParent !== null)
  checked.interactive = interactive.length
  interactive.forEach(el => {
    const t = el as HTMLElement
    const tag = el.tagName.toLowerCase()
    if (tag === 'a' || tag === 'button' || el.getAttribute('role') === 'button') {
      const name = (t.getAttribute('aria-label') || t.textContent || t.getAttribute('title') || '').trim()
      if (!name && !t.querySelector('img[alt]')) add('Controls need an accessible name', 'high', el, 'No text, aria-label or title')
    } else if ((el as HTMLInputElement).type !== 'hidden' && (el as HTMLInputElement).type !== 'file') {
      const id = t.id
      const labelled = t.getAttribute('aria-label') || t.getAttribute('aria-labelledby') || (id && root.querySelector(`label[for="${win.CSS.escape(id)}"]`)) || t.closest('label')
      if (!labelled) add('Form fields need labels', 'high', el, 'No label, aria-label or aria-labelledby')
    }
    const r = t.getBoundingClientRect()
    if (r.width > 0 && (r.width < 24 || r.height < 24)) add('Touch targets should be at least 24x24px', 'low', el, `${Math.round(r.width)}x${Math.round(r.height)}px`)
  })

  const heads = Array.from(root.querySelectorAll('h1,h2,h3,h4,h5,h6'))
  checked.headings = heads.length
  const h1s = heads.filter(h => h.tagName === 'H1').length
  if (h1s !== 1) add('Page should have exactly one h1', 'medium', doc.body, `Found ${h1s}`)
  let prev = 0
  heads.forEach(h => { const lv = Number(h.tagName[1]); if (prev && lv - prev > 1) add('Heading levels should not skip', 'medium', h, `h${prev} followed by h${lv}`); prev = lv })

  if (!doc.documentElement.lang) add('Document language', 'medium', doc.documentElement, 'Missing lang attribute')
  if (!root.querySelector('main, [role=main]')) add('Landmarks', 'medium', doc.body, 'No <main> landmark')
  if (!root.querySelector('nav, [role=navigation]')) add('Landmarks', 'low', doc.body, 'No <nav> landmark')

  // colour contrast on a sample of visible text nodes
  const textEls: HTMLElement[] = []
  const walker = doc.createTreeWalker(root, NodeFilter.SHOW_TEXT)
  let n: Node | null
  while ((n = walker.nextNode()) && textEls.length < 400) {
    const p = n.parentElement
    if (p && n.textContent && n.textContent.trim().length > 1 && p.offsetParent !== null && !textEls.includes(p)) textEls.push(p)
  }
  let contrastChecked = 0
  textEls.forEach(el => {
    const cs = win.getComputedStyle(el)
    const fg = parseRgb(cs.color)
    if (!fg || cs.visibility === 'hidden') return
    const bg = effectiveBg(el)
    const ratio = contrast([fg[0], fg[1], fg[2]], bg)
    contrastChecked++
    const size = parseFloat(cs.fontSize), bold = parseInt(cs.fontWeight) >= 700
    const large = size >= 24 || (size >= 18.66 && bold)
    if (ratio < (large ? 3 : 4.5)) add('Text contrast (WCAG AA)', ratio < 3 ? 'high' : 'medium', el, `Ratio ${ratio.toFixed(2)}:1`)
  })
  checked.contrast = contrastChecked

  const nav = win.performance.getEntriesByType('navigation')[0] as PerformanceNavigationTiming | undefined
  const fcp = win.performance.getEntriesByName('first-contentful-paint')[0]
  const res = win.performance.getEntriesByType('resource') as PerformanceResourceTiming[]
  const perf: AuditResult['perf'] = {
    ttfb: nav ? Math.round(nav.responseStart) : undefined, dcl: nav ? Math.round(nav.domContentLoadedEventEnd) : undefined, load: nav ? Math.round(nav.loadEventEnd) : undefined,
    fcp: fcp ? Math.round(fcp.startTime) : undefined, lcp: lcp ? Math.round(lcp) : undefined, cls: Math.round(cls * 1000) / 1000, resources: res.length,
    transferKb: Math.round(res.reduce((a, r) => a + (r.transferSize || 0), 0) / 1024)
  }

  const vit = ((win as any).__sl_vitals?.() ?? { lcp, cls }) as { lcp: number; cls: number }
  perf.lcp = vit.lcp ? Math.round(vit.lcp) : undefined
  perf.cls = Math.round(vit.cls * 1000) / 1000
  const penalty = issues.reduce((a, i) => a + (i.severity === 'high' ? 6 : i.severity === 'medium' ? 3 : 0.75), 0)
  let score = Math.max(0, 100 - penalty)
  if (perf.lcp && perf.lcp > 4000) score -= 5
  if (perf.cls && perf.cls > 0.25) score -= 5
  return { score: Math.round(Math.max(0, score)), issues, checked, perf }
}
