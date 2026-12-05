import React, { useRef, useState } from 'react'
import { ChevronDown, Play, ScanSearch } from 'lucide-react'
import { api, Session, ApiError } from '../../lib/api'
import { AuditResult, runAudit } from '../../lib/auditor'
import { Badge, Bar, Card, CardTitle, ErrorNote, Skeleton, Spinner, Stat, Tabs, useAsync, useToast, cx } from '../../components/ui'
import { BarRows } from '../../components/charts'

const CAND_PAGES: [string, string][] = [['/c', 'Dashboard'], ['/c/resume', 'Resume & Skills'], ['/c/report', 'Skill Gap Report'], ['/c/jobs', 'Jobs'], ['/c/tracker', 'Job Tracker'], ['/c/academy', 'Academy'], ['/c/interview', 'Practice Interview'], ['/c/settings', 'Profile & Privacy']]
const REC_PAGES: [string, string][] = [['/r', 'Dashboard'], ['/r/talent', 'Talent Search'], ['/r/jobs', 'Jobs'], ['/r/matching', 'Job Matching'], ['/r/pipeline', 'Pipeline'], ['/r/compare', 'Compare']]
const sleep = (ms: number) => new Promise(r => setTimeout(r, ms))

function auditRoute(route: string): Promise<AuditResult> {
  return new Promise((resolve, reject) => {
    const f = document.createElement('iframe')
    f.setAttribute('aria-hidden', 'true'); f.tabIndex = -1
    f.style.cssText = 'position:fixed;left:-10000px;top:0;width:1280px;height:900px;border:0;visibility:hidden'
    f.src = `${location.origin}${location.pathname}#${route}`
    const done = () => { f.remove() }
    f.onload = async () => {
      try {
        const doc = f.contentDocument!
        for (let i = 0; i < 24; i++) { await sleep(250); if (doc.querySelector('main h1') && !doc.querySelector('main .skeleton')) break }
        await sleep(700)
        const res = runAudit(doc.body)
        done(); resolve(res)
      } catch (e) { done(); reject(e) }
    }
    document.body.appendChild(f)
  })
}

const sevTone = { high: 'rose', medium: 'amber', low: 'neutral' } as const
const scoreTone = (s: number) => (s >= 90 ? 'text-emerald-700' : s >= 75 ? 'text-amber-700' : 'text-rose-700')

function AuditPanel({ session }: { session: Session }) {
  const pages = session.role === 'CANDIDATE' ? CAND_PAGES : REC_PAGES
  const [results, setResults] = useState<Record<string, AuditResult | 'error'>>({}); const [running, setRunning] = useState<string | null>(null); const [open, setOpen] = useState<string | null>(null)
  const stop = useRef(false)
  const runAll = async () => {
    stop.current = false; setResults({})
    for (const [route] of pages) {
      if (stop.current) break
      setRunning(route)
      try { const r = await auditRoute(route); setResults(p => ({ ...p, [route]: r })) } catch { setResults(p => ({ ...p, [route]: 'error' })) }
    }
    setRunning(null)
  }
  const done = Object.values(results).filter((r): r is AuditResult => r !== 'error')
  const avg = done.length ? Math.round(done.reduce((a, r) => a + r.score, 0) / done.length) : null
  const allIssues = done.flatMap(r => r.issues)
  const byRule = Object.entries(allIssues.reduce<Record<string, number>>((a, i) => { a[i.rule] = (a[i.rule] || 0) + 1; return a }, {})).map(([label, value]) => ({ label, value })).sort((a, b) => b.value - a.value).slice(0, 6)
  return (
    <div className="space-y-6">
      <Card>
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div className="max-w-2xl"><CardTitle icon={<ScanSearch className="h-4 w-4 text-brand-600" aria-hidden />}>Accessibility and performance audit</CardTitle><p className="text-sm text-slate-700 -mt-2">Loads each page of your workspace in a hidden frame and checks image alternatives, control names, form labels, heading structure, landmarks, WCAG AA colour contrast, touch-target size, and web vitals (FCP, LCP, CLS).</p></div>
          <button className="btn-primary" disabled={!!running} onClick={runAll}>{running ? <><Spinner className="h-4 w-4 !text-white" />Auditing…</> : <><Play className="h-4 w-4" aria-hidden />Audit all pages</>}</button>
        </div>
      </Card>
      {(done.length > 0 || running) && (
        <div className="grid sm:grid-cols-3 gap-4">
          <Stat label="Average accessibility score" value={avg ?? '–'} hint={`${done.length} of ${pages.length} pages audited`} icon={<ScanSearch className="h-5 w-5" aria-hidden />} tone={avg !== null && avg >= 90 ? 'green' : 'amber'} />
          <Stat label="Issues found" value={allIssues.length} hint={`${allIssues.filter(i => i.severity === 'high').length} high severity`} tone="amber" />
          <Card><p className="text-sm font-medium text-slate-600 mb-3">Most common issues</p>{byRule.length ? <BarRows rows={byRule} tone="#E11D48" /> : <p className="text-sm text-emerald-700 font-semibold">No issues found so far.</p>}</Card>
        </div>
      )}
      <Card pad={false}>
        <table className="w-full"><caption className="sr-only">Audit results per page</caption><thead><tr><th className="th">Page</th><th className="th text-right">Score</th><th className="th text-right">Issues</th><th className="th text-right">FCP</th><th className="th text-right">LCP</th><th className="th text-right">CLS</th><th className="th"><span className="sr-only">Details</span></th></tr></thead>
          <tbody>{pages.map(([route, name]) => { const r = results[route]; const ok = r && r !== 'error' ? r : null; return (
            <React.Fragment key={route}>
              <tr><td className="td font-bold text-slate-900">{name}<span className="block text-xs font-normal text-slate-500 font-mono">{route}</span></td>
                <td className={cx('td text-right font-extrabold tabular-nums', ok && scoreTone(ok.score))}>{running === route ? <Spinner className="h-4 w-4 inline" /> : ok ? ok.score : r === 'error' ? 'error' : '–'}</td>
                <td className="td text-right tabular-nums">{ok ? `${ok.issues.length}` : '–'}</td><td className="td text-right tabular-nums">{ok?.perf.fcp ? `${ok.perf.fcp} ms` : '–'}</td><td className="td text-right tabular-nums">{ok?.perf.lcp ? `${ok.perf.lcp} ms` : '–'}</td><td className="td text-right tabular-nums">{ok ? ok.perf.cls : '–'}</td>
                <td className="td text-right">{ok && ok.issues.length > 0 && <button className="btn-ghost btn-sm" aria-expanded={open === route} onClick={() => setOpen(open === route ? null : route)}>Details<ChevronDown className={cx('h-3.5 w-3.5 transition-transform', open === route && 'rotate-180')} aria-hidden /></button>}</td></tr>
              {ok && open === route && <tr><td colSpan={7} className="bg-slate-50 px-5 py-4"><ul className="space-y-2">{ok.issues.slice(0, 25).map((i, k) => <li key={k} className="flex gap-3 items-start text-sm"><Badge tone={sevTone[i.severity]}>{i.severity}</Badge><div><p className="font-semibold text-slate-900">{i.rule}</p><p className="text-slate-700 font-mono text-xs break-all">{i.element}</p><p className="text-slate-600">{i.detail}</p></div></li>)}{ok.issues.length > 25 && <li className="text-xs text-slate-600">and {ok.issues.length - 25} more</li>}</ul></td></tr>}
            </React.Fragment>) })}</tbody></table>
      </Card>
    </div>
  )
}

function UsabilityPanel() {
  const { data, error, loading, reload } = useAsync(() => api.uxSummary(), [])
  if (loading) return <Skeleton className="h-72" />
  if (error || !data) return <ErrorNote error={error} onRetry={reload} />
  return (
    <div className="space-y-6">
      <div className="grid sm:grid-cols-2 xl:grid-cols-4 gap-4">
        <Stat label="Sessions recorded" value={data.sessions} hint={`${data.events} interaction events`} />
        <Stat label="Task success rate" value={data.tasks.length ? `${Math.round((data.tasks.reduce((a: number, t: any) => a + t.success_rate, 0) / data.tasks.length) * 100)}%` : '–'} hint={`${data.tasks.length} task types measured`} tone="green" />
        <Stat label="Errors per 100 interactions" value={data.error_rate_per_100} hint={`${data.errors} errors`} tone="amber" />
        <Stat label="Rage clicks" value={data.rage_clicks} hint="3+ rapid clicks in one spot" tone="sky" />
      </div>
      <Card pad={false}><div className="p-5 pb-3"><CardTitle right={<button className="btn-secondary btn-sm" onClick={reload}>Refresh</button>}>Task usability</CardTitle></div>
        {data.tasks.length ? <div className="overflow-x-auto scroll-thin"><table className="w-full min-w-[640px]"><thead><tr><th className="th">Task</th><th className="th text-right">Attempts</th><th className="th text-right">Success</th><th className="th text-right">Median time</th><th className="th text-right">Target</th><th className="th">Efficiency</th></tr></thead>
          <tbody>{data.tasks.map((t: any) => <tr key={t.task}><td className="td font-semibold text-slate-900">{String(t.task).replace(/_/g, ' ')}</td><td className="td text-right tabular-nums">{t.attempts}</td><td className="td text-right tabular-nums">{Math.round(t.success_rate * 100)}%</td><td className="td text-right tabular-nums">{t.median_time_s != null ? `${t.median_time_s}s` : '–'}</td><td className="td text-right tabular-nums">{t.target_time_s ? `${t.target_time_s}s` : '–'}</td><td className="td w-40">{t.efficiency != null ? <div><Bar value={Math.min(100, t.efficiency * 100)} tone={t.efficiency >= 1 ? 'green' : 'amber'} /><span className="text-xs text-slate-600">{t.efficiency >= 1 ? 'Faster than target' : 'Slower than target'}</span></div> : '–'}</td></tr>)}</tbody></table></div>
          : <p className="px-5 pb-6 text-sm text-slate-700">No tasks recorded yet. Use the app (upload a resume, run a gap report, apply to a job, search candidates) and come back: every task is timed automatically.</p>}
      </Card>
      <Card pad={false}><div className="p-5 pb-3"><CardTitle>Pages</CardTitle></div>
        <div className="overflow-x-auto scroll-thin"><table className="w-full min-w-[480px]"><thead><tr><th className="th">Page</th><th className="th text-right">Views</th><th className="th text-right">Avg. time on page</th><th className="th text-right">Errors</th></tr></thead>
          <tbody>{data.pages.map((p: any) => <tr key={p.page}><td className="td font-mono text-xs">{p.page}</td><td className="td text-right tabular-nums">{p.views}</td><td className="td text-right tabular-nums">{p.avg_dwell_s != null ? `${p.avg_dwell_s}s` : '–'}</td><td className="td text-right tabular-nums">{p.errors}</td></tr>)}{!data.pages.length && <tr><td className="td text-slate-600" colSpan={4}>No page views yet.</td></tr>}</tbody></table></div></Card>
      <p className="text-xs text-slate-600">Telemetry records page names, click labels, timings and error counts. It never stores typed text or resume content, and can be switched off in Profile and Privacy.</p>
    </div>
  )
}

const LIKERT = ['Strongly disagree', 'Disagree', 'Neutral', 'Agree', 'Strongly agree']
function SusPanel() {
  const items = useAsync(() => api.susItems(), []); const sum = useAsync(() => api.uxSummary(), [])
  const [ans, setAns] = useState<number[]>(Array(10).fill(0)); const [comments, setComments] = useState(''); const [out, setOut] = useState<{ score: number; grade: string } | null>(null); const [err, setErr] = useState<string | null>(null); const toast = useToast()
  if (items.loading) return <Skeleton className="h-96" />
  if (items.error || !items.data) return <ErrorNote error={items.error} />
  const submit = async () => { setErr(null); try { const r = await api.submitSus(ans, comments); setOut(r); sum.reload(); toast.push('success', 'Thank you. Your SUS response was recorded.') } catch (e) { setErr(e instanceof ApiError ? e.message : 'Could not submit') } }
  const s = sum.data?.sus
  return (
    <div className="grid xl:grid-cols-3 gap-6">
      <Card className="xl:col-span-2"><CardTitle>System Usability Scale</CardTitle>
        <p className="text-sm text-slate-700 mb-5">Ten standard statements, answered after using SkillLens. Scores run from 0 to 100; 68 is the industry average.</p>
        <ol className="space-y-5">{items.data.items.map((t, i) => (
          <li key={i}><fieldset><legend className="text-sm font-semibold text-slate-900 mb-2">{i + 1}. {t}</legend>
            <div className="grid grid-cols-5 gap-1.5">{LIKERT.map((l, v) => <label key={l} className={cx('rounded-lg border text-center py-2 px-1 cursor-pointer text-xs font-medium leading-tight', ans[i] === v + 1 ? 'border-brand-600 bg-brand-50 text-brand-900 ring-1 ring-brand-600' : 'border-slate-300 text-slate-700 hover:bg-slate-50')}><input type="radio" className="sr-only" name={`sus${i}`} checked={ans[i] === v + 1} onChange={() => setAns(ans.map((a, k) => k === i ? v + 1 : a))} />{v + 1}<span className="hidden sm:block font-normal text-slate-600 mt-0.5">{l}</span></label>)}</div></fieldset></li>))}</ol>
        <label className="label mt-6" htmlFor="sc">Comments (optional)</label><textarea id="sc" className="input !py-2 min-h-[80px]" value={comments} onChange={e => setComments(e.target.value)} />
        <div className="mt-3"><ErrorNote error={err} /></div>
        <div className="flex items-center justify-between mt-4"><span className="text-xs text-slate-600">{ans.filter(Boolean).length} of 10 answered</span><button className="btn-primary" disabled={ans.some(a => !a)} onClick={submit}>Submit responses</button></div>
        {out && <div className="mt-5 rounded-lg bg-emerald-50 border border-emerald-200 p-4"><p className="font-bold text-emerald-900">Your SUS score: {out.score} ({out.grade})</p></div>}
      </Card>
      <div className="space-y-6">
        <Card><CardTitle>All responses</CardTitle>{s && s.responses ? <><p className="text-4xl font-extrabold text-slate-900">{s.mean}</p><p className="text-sm font-semibold text-slate-700 mt-1">{s.grade} · {s.responses} response{s.responses === 1 ? '' : 's'}</p><div className="mt-4"><Bar value={s.mean} tone={s.mean >= 68 ? 'green' : 'amber'} /><div className="flex justify-between text-[11px] text-slate-600 mt-1"><span>0</span><span>68 average</span><span>100</span></div></div></> : <p className="text-sm text-slate-600">No responses yet.</p>}</Card>
        <Card><CardTitle>Grade scale</CardTitle><ul className="text-sm space-y-1.5 text-slate-700">{[['85+', 'Excellent'], ['73-84', 'Good'], ['52-72', 'OK'], ['39-51', 'Poor'], ['below 39', 'Awful']].map(([r, g]) => <li key={g} className="flex justify-between"><span>{g}</span><span className="tabular-nums text-slate-600">{r}</span></li>)}</ul></Card>
      </div>
    </div>
  )
}

function HeuristicPanel() {
  const items = useAsync(() => api.heuristicItems(), []); const sum = useAsync(() => api.uxSummary(), [])
  const [r, setR] = useState<number[]>(Array(10).fill(3)); const [out, setOut] = useState<number | null>(null); const toast = useToast()
  if (items.loading) return <Skeleton className="h-96" />
  if (items.error || !items.data) return <ErrorNote error={items.error} />
  const h = sum.data?.heuristics
  return (
    <div className="grid xl:grid-cols-3 gap-6">
      <Card className="xl:col-span-2"><CardTitle>Nielsen heuristic evaluation</CardTitle>
        <p className="text-sm text-slate-700 mb-5">Rate how well SkillLens satisfies each of Nielsen's ten usability heuristics: 1 means major problems, 5 means fully satisfied.</p>
        <ul className="space-y-4">{items.data.items.map((t, i) => (<li key={t} className="flex items-center gap-4 flex-wrap"><label htmlFor={`h${i}`} className="text-sm font-semibold text-slate-900 flex-1 min-w-[220px]">{i + 1}. {t}</label><input id={`h${i}`} type="range" min={1} max={5} step={1} value={r[i]} onChange={e => setR(r.map((x, k) => k === i ? Number(e.target.value) : x))} className="accent-brand-600 w-40" /><span className="w-6 text-center font-extrabold text-slate-900">{r[i]}</span></li>))}</ul>
        <div className="flex justify-end mt-6"><button className="btn-primary" onClick={async () => { const x = await api.submitHeuristics(r); setOut(x.score); sum.reload(); toast.push('success', 'Heuristic evaluation recorded') }}>Submit evaluation</button></div>
        {out !== null && <p className="mt-4 rounded-lg bg-emerald-50 border border-emerald-200 p-4 font-bold text-emerald-900">Heuristic score: {out}%</p>}
      </Card>
      <Card><CardTitle>Average ratings</CardTitle>{h && h.responses ? <><p className="text-sm text-slate-700 mb-4">{h.responses} evaluation{h.responses === 1 ? '' : 's'} · overall {h.score}%</p><BarRows max={5} rows={h.items.map((t: string, i: number) => ({ label: t, value: h.averages[i], note: h.averages[i].toFixed(1) }))} /></> : <p className="text-sm text-slate-600">No evaluations yet.</p>}</Card>
    </div>
  )
}

export default function UxLab({ session }: { session: Session }) {
  const [t, setT] = useState<'audit' | 'usability' | 'sus' | 'heuristics'>('audit')
  return (
    <div className="space-y-6">
      <Tabs label="UX lab tools" value={t} onChange={setT} tabs={[{ id: 'audit', label: 'Accessibility & performance' }, { id: 'usability', label: 'Task usability' }, { id: 'sus', label: 'SUS survey' }, { id: 'heuristics', label: 'Heuristic evaluation' }]} />
      {t === 'audit' && <AuditPanel session={session} />}
      {t === 'usability' && <UsabilityPanel />}
      {t === 'sus' && <SusPanel />}
      {t === 'heuristics' && <HeuristicPanel />}
    </div>
  )
}
