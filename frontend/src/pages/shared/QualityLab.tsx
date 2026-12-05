import React, { useState } from 'react'
import { Activity, Boxes, FlaskConical, Gauge, RefreshCw, Sigma, MousePointerClick } from 'lucide-react'
import { api, Session } from '../../lib/api'
import { Badge, Bar, Card, CardTitle, ErrorNote, PageHeader, Skeleton, Stat, Tabs, useAsync, cx } from '../../components/ui'
import { BarRows, Donut } from '../../components/charts'
import UxLab from './UxLab'

type Tab = 'overview' | 'results' | 'metrics' | 'validation' | 'ranking' | 'ux' | 'health'
const RANK_TONE: Record<string, 'green' | 'sky' | 'amber' | 'rose'> = { A: 'green', B: 'sky', C: 'amber', D: 'amber', E: 'rose', F: 'rose' }
const fmt = (n: number) => n.toLocaleString()

const Unavail = ({ what, reason }: { what: string; reason?: string }) => <p className="text-sm text-amber-900 bg-amber-50 border border-amber-200 rounded-lg px-3 py-2"><b>{what}: Unavailable.</b> {reason}</p>

function ResultsTab() {
  const { data, error, loading, reload, setData } = useAsync(() => api.latestMeasurements(), [])
  const [running, setRunning] = useState(false); const [runErr, setRunErr] = useState<string | null>(null)
  if (loading) return <Skeleton className="h-96" />
  if (error) return <ErrorNote error={error} onRetry={reload} />
  const run = async () => { setRunning(true); setRunErr(null); try { setData(await api.runMeasurements()) } catch (e: any) { setRunErr(e.message) } finally { setRunning(false) } }
  const d = data
  const ba = d?.before_after, t = d?.tests, cv = d?.coverage, rk = d?.ranking, rt = d?.runtime
  return (
    <div className="space-y-6">
      <Card><div className="flex flex-wrap items-center justify-between gap-4">
        <div className="max-w-2xl"><CardTitle icon={<Sigma className="h-4 w-4 text-brand-600" aria-hidden />}>Measurement run</CardTitle>
          <p className="text-sm text-slate-700 -mt-2">Runs the real tools: code metrics, Radon comparison, the test suite with coverage, the ranking benchmark and runtime timings. Results are saved to <code className="font-mono">storage/metrics/latest.json</code>, with charts in <code className="font-mono">docs/figures</code> and the report at <code className="font-mono">docs/software_metrics_report.md</code>.{d?.generated_at && <> Last run: {new Date(d.generated_at).toLocaleString()}.</>}</p></div>
        <button className="btn-primary" disabled={running} onClick={run}>{running ? <><RefreshCw className="h-4 w-4 animate-spin" aria-hidden />Running (tests can take a minute)…</> : <><RefreshCw className="h-4 w-4" aria-hidden />Run measurements</>}</button></div>
        <div className="mt-3"><ErrorNote error={runErr} /></div></Card>
      {!d || d.available === false ? <Card><p className="text-sm text-slate-700">{d?.reason || 'No results yet. Press Run measurements.'}</p></Card> : (<>
        {ba?.available ? (<>
          <Card pad={false}><div className="p-5 pb-3"><CardTitle>Before vs after the complexity refactoring</CardTitle><p className="text-xs text-slate-600 -mt-2">{ba.note}</p></div>
            <div className="overflow-x-auto scroll-thin"><table className="w-full min-w-[520px]"><thead><tr><th className="th">Metric</th><th className="th text-right">Before</th><th className="th text-right">After</th><th className="th text-right">Change</th></tr></thead>
              <tbody>{ba.rows.map((r: any) => { const dl = typeof r.before === 'number' && typeof r.after === 'number' ? r.after - r.before : null; return <tr key={r.key}><td className="td font-semibold">{r.label}</td><td className="td text-right tabular-nums">{r.before}</td><td className="td text-right tabular-nums font-bold">{r.after}</td><td className="td text-right tabular-nums text-slate-600">{dl === null ? '–' : `${dl > 0 ? '+' : ''}${Math.round(dl * 100) / 100}`}</td></tr> })}</tbody></table></div></Card>
          <div className="grid lg:grid-cols-2 gap-6">
            <Card><CardTitle>Worst functions: complexity before</CardTitle><BarRows tone="#E11D48" rows={ba.hotspots.map((h: any) => ({ label: h.name, value: h.before }))} max={Math.max(...ba.hotspots.map((h: any) => h.before))} /></Card>
            <Card><CardTitle>The same functions after</CardTitle><BarRows tone="#059669" rows={ba.hotspots.map((h: any) => ({ label: h.name, value: h.after ?? 0, note: h.after == null ? 'split' : String(h.after) }))} max={Math.max(...ba.hotspots.map((h: any) => h.before))} /></Card>
            <Card><CardTitle>Functions per complexity rank: before</CardTitle><BarRows tone="#E11D48" rows={Object.entries(ba.rank_before).map(([k, v]) => ({ label: `Rank ${k}`, value: v as number }))} /></Card>
            <Card><CardTitle>Functions per complexity rank: after</CardTitle><BarRows tone="#059669" rows={Object.entries(ba.rank_after).map(([k, v]) => ({ label: `Rank ${k}`, value: v as number }))} /></Card>
          </div></>) : <Unavail what="Before/after" reason={ba?.reason} />}
        <div className="grid lg:grid-cols-2 gap-6">
          <Card><CardTitle>Tests and coverage</CardTitle>
            {t?.available ? <p className="text-sm text-slate-800"><b>{t.passed}</b> passed · <b>{t.failed}</b> failed · <b>{t.skipped}</b> skipped · <b>{t.errors}</b> errors in {t.duration_s} s</p> : <Unavail what="Tests" reason={t?.reason} />}
            <div className="mt-3">{cv?.available ? <><p className="text-sm font-bold text-slate-900">Coverage {cv.percent_covered}%</p><Bar value={cv.percent_covered} tone="green" /><p className="text-xs text-slate-600 mt-1">{cv.covered_lines} of {cv.num_statements} statements</p></> : <Unavail what="Coverage" reason={cv?.reason} />}</div></Card>
          <Card><CardTitle>Runtime performance</CardTitle>
            {rt?.resume_pipeline?.p50_ms != null ? <p className="text-sm text-slate-800">Resume extraction: p50 <b>{rt.resume_pipeline.p50_ms} ms</b> · p95 <b>{rt.resume_pipeline.p95_ms} ms</b> · max {rt.resume_pipeline.max_ms} ms ({rt.resume_pipeline.samples} runs)</p> : <Unavail what="Resume pipeline" reason={rt?.resume_pipeline?.reason} />}
            <div className="mt-3">{rt?.api_latency?.avg_ms != null ? <p className="text-sm text-slate-800">API latency: avg <b>{rt.api_latency.avg_ms} ms</b> · p95 <b>{rt.api_latency.p95_ms} ms</b> ({rt.api_latency.samples} requests)</p> : <Unavail what="API latency" reason={rt?.api_latency?.reason} />}</div></Card>
        </div>
        <Card><CardTitle>Ranking benchmark (synthetic data)</CardTitle>
          {rk?.available ? <><p className="text-xs text-slate-600 mb-3">{rk.dataset_note}</p><div className="overflow-x-auto"><table className="w-full min-w-[480px]"><thead><tr><th className="th">Method</th><th className="th text-right">P@3</th><th className="th text-right">R@3</th><th className="th text-right">MRR</th><th className="th text-right">MAP</th><th className="th text-right">NDCG@5</th></tr></thead>
            <tbody>{rk.summary.map((r: any) => <tr key={r.method}><td className="td font-bold">{r.method}</td><td className="td text-right tabular-nums">{r.precision_at_3.toFixed(3)}</td><td className="td text-right tabular-nums">{r.recall_at_3.toFixed(3)}</td><td className="td text-right tabular-nums">{r.mrr.toFixed(3)}</td><td className="td text-right tabular-nums">{r.map.toFixed(3)}</td><td className="td text-right tabular-nums">{r.ndcg_at_5.toFixed(3)}</td></tr>)}</tbody></table></div></> : <Unavail what="Ranking" reason={rk?.reason} />}</Card>
        <Card><CardTitle>Saved outputs</CardTitle><ul className="text-sm font-mono text-slate-700 space-y-1">{[...d.outputs.charts, d.outputs.csv, d.outputs.report, d.outputs.json].map((f: string) => <li key={f}>{f}</li>)}</ul>
          <p className="text-xs text-slate-600 mt-3">Regenerate from a terminal: <code className="font-mono">python -m backend.metrics.measurements</code>. UI/UX findings (accessibility audit, task telemetry, SUS) are on the UX lab tab.</p></Card>
      </>)}
    </div>
  )
}

function MetricsTab() {
  const { data: m, error, loading, reload } = useAsync(() => api.codebase(), [])
  const [refreshing, setRefreshing] = useState(false)
  if (loading) return <Skeleton className="h-96" />
  if (error || !m) return <ErrorNote error={error} onRetry={reload} />
  const s = m.summary
  const rankParts = Object.entries(m.cc_rank_distribution as Record<string, number>).map(([k, v]) => ({ label: `Rank ${k}`, value: v, color: { A: '#059669', B: '#0EA5E9', C: '#F59E0B', D: '#F97316', E: '#E11D48', F: '#9F1239' }[k] as string }))
  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between flex-wrap gap-3"><p className="text-sm text-slate-700 max-w-3xl">Static analysis of this project's own source code: {fmt(s.python_files)} Python files and {fmt(s.ts_files)} TypeScript files. Computed live with the standard library only, no external metrics package.</p>
        <button className="btn-secondary" disabled={refreshing} onClick={async () => { setRefreshing(true); await api.codebase(true); await reload(); setRefreshing(false) }}><RefreshCw className={cx('h-4 w-4', refreshing && 'animate-spin')} aria-hidden />Recompute</button></div>
      <div className="grid sm:grid-cols-2 xl:grid-cols-4 gap-4">
        <Stat label="Source lines (SLOC)" value={fmt(s.sloc)} hint={`${fmt(s.loc)} physical · ${(s.comment_ratio * 100).toFixed(1)}% comments`} icon={<Sigma className="h-5 w-5" aria-hidden />} />
        <Stat label="Avg. cyclomatic complexity" value={s.avg_cc} hint={`${s.functions_cc_over_10} of ${s.functions} functions above 10 · max ${s.max_cc}`} icon={<Activity className="h-5 w-5" aria-hidden />} tone="amber" />
        <Stat label="Maintainability index" value={`${s.maintainability_index}`} hint={`Rank ${s.mi_rank} (0-100, higher is better)`} icon={<Gauge className="h-5 w-5" aria-hidden />} tone="green" />
        <Stat label="Duplication" value={`${s.duplication_pct}%`} hint="6-line normalised windows" icon={<Boxes className="h-5 w-5" aria-hidden />} tone="sky" />
      </div>
      <div className="grid lg:grid-cols-3 gap-6">
        <Card><CardTitle>Complexity ranks (functions)</CardTitle><Donut parts={rankParts} center={<div><p className="text-2xl font-extrabold text-slate-900">{s.functions}</p><p className="text-xs text-slate-600">functions</p></div>} />
          <p className="text-xs text-slate-600 mt-4">A: 1-5 · B: 6-10 · C: 11-20 · D: 21-30 · E: 31-40 · F: 41+</p></Card>
        <Card><CardTitle>Halstead and OO summary</CardTitle>
          <dl className="grid grid-cols-2 gap-x-4 gap-y-3 text-sm">
            <div><dt className="text-slate-600">Volume</dt><dd className="font-bold text-slate-900">{fmt(s.halstead_volume)}</dd></div><div><dt className="text-slate-600">Effort</dt><dd className="font-bold text-slate-900">{fmt(s.halstead_effort)}</dd></div>
            <div><dt className="text-slate-600">Classes</dt><dd className="font-bold text-slate-900">{s.classes}</dd></div><div><dt className="text-slate-600">Avg WMC</dt><dd className="font-bold text-slate-900">{s.avg_wmc}</dd></div>
            <div><dt className="text-slate-600">Avg CBO</dt><dd className="font-bold text-slate-900">{s.avg_cbo}</dd></div><div><dt className="text-slate-600">React components</dt><dd className="font-bold text-slate-900">{s.ts_components}</dd></div>
          </dl></Card>
        <Card><CardTitle>Complexity hotspots</CardTitle>
          <ul className="space-y-2.5">{m.hotspots.slice(0, 6).map((h: any) => <li key={h.file + h.name} className="flex items-center justify-between gap-3 text-sm"><span className="truncate"><span className="font-semibold text-slate-900">{h.name}</span><span className="block text-xs text-slate-600 truncate">{h.file}:{h.line}</span></span><Badge tone={RANK_TONE[h.rank]}>CC {h.cc} · {h.rank}</Badge></li>)}</ul></Card>
      </div>
      <Card pad={false}><div className="p-5 pb-3"><CardTitle>Files by maintainability (lowest first)</CardTitle></div>
        <div className="overflow-x-auto scroll-thin max-h-[420px]"><table className="w-full min-w-[760px]"><thead className="sticky top-0"><tr><th className="th">File</th><th className="th text-right">SLOC</th><th className="th text-right">Functions</th><th className="th text-right">CC total</th><th className="th text-right">Volume</th><th className="th text-right">MI</th></tr></thead>
          <tbody>{m.files.slice(0, 40).map((f: any) => <tr key={f.path}><td className="td font-mono text-xs">{f.path}</td><td className="td text-right tabular-nums">{f.sloc}</td><td className="td text-right tabular-nums">{f.functions}</td><td className="td text-right tabular-nums">{f.cc_total}</td><td className="td text-right tabular-nums">{fmt(f.volume)}</td><td className="td text-right"><Badge tone={RANK_TONE[f.mi_rank]}>{f.mi} · {f.mi_rank}</Badge></td></tr>)}</tbody></table></div></Card>
      <div className="grid xl:grid-cols-2 gap-6">
        <Card pad={false}><div className="p-5 pb-3"><CardTitle>Chidamber and Kemerer metrics (top classes by WMC)</CardTitle></div>
          <div className="overflow-x-auto scroll-thin"><table className="w-full min-w-[520px]"><thead><tr><th className="th">Class</th>{['WMC', 'NOM', 'DIT', 'NOC', 'CBO', 'RFC', 'LCOM'].map(h => <th key={h} className="th text-right">{h}</th>)}</tr></thead>
            <tbody>{m.ck.slice(0, 14).map((c: any) => <tr key={c.file + c.class}><td className="td font-semibold">{c.class}</td>{['WMC', 'NOM', 'DIT', 'NOC', 'CBO', 'RFC', 'LCOM'].map(k => <td key={k} className="td text-right tabular-nums">{c[k]}</td>)}</tr>)}</tbody></table></div></Card>
        <Card pad={false}><div className="p-5 pb-3"><CardTitle>Module coupling (most unstable first)</CardTitle></div>
          <div className="overflow-x-auto scroll-thin"><table className="w-full min-w-[480px]"><thead><tr><th className="th">Module</th><th className="th text-right">Ca</th><th className="th text-right">Ce</th><th className="th text-right">Instability</th></tr></thead>
            <tbody>{m.coupling.filter((c: any) => c.Ca + c.Ce > 0).slice(0, 14).map((c: any) => <tr key={c.module}><td className="td font-mono text-xs">{c.module}</td><td className="td text-right tabular-nums">{c.Ca}</td><td className="td text-right tabular-nums">{c.Ce}</td><td className="td text-right tabular-nums">{c.instability}</td></tr>)}</tbody></table></div>
          <p className="text-xs text-slate-600 px-5 py-3 border-t border-slate-100">Ca: modules depending on this one. Ce: modules this one depends on. Instability = Ce / (Ca + Ce).</p></Card>
      </div>
    </div>
  )
}

function ValidationTab() {
  const { data, error, loading, reload } = useAsync(() => api.validation(), [])
  if (loading) return <Skeleton className="h-80" />
  if (error || !data) return <ErrorNote error={error} onRetry={reload} />
  const r = data.radon, f = data.flake8
  return (
    <div className="space-y-6">
      <Card><CardTitle icon={<Sigma className="h-4 w-4 text-brand-600" aria-hidden />}>Validating our metrics engine against Radon</CardTitle>
        <p className="text-sm text-slate-700 max-w-3xl">Radon is an established, widely used Python metrics tool. Running both tools on the same source files shows whether our custom AST engine produces trustworthy numbers.</p></Card>
      {!r.available ? (
        <Card><p className="text-sm font-semibold text-amber-900 bg-amber-50 border border-amber-200 rounded-lg px-4 py-3">Radon is not installed. Run <code className="font-mono">{r.install}</code> in the backend environment and restart the backend.</p></Card>
      ) : (<>
        <div className="grid sm:grid-cols-2 xl:grid-cols-4 gap-4">
          <Stat label="Function CC exact agreement" value={r.function_cc_exact_agreement != null ? `${Math.round(r.function_cc_exact_agreement * 100)}%` : '–'} hint={`${r.functions_matched} functions matched`} icon={<Gauge className="h-5 w-5" aria-hidden />} tone="green" />
          <Stat label="Within ±1 of Radon" value={r.function_cc_within_1 != null ? `${Math.round(r.function_cc_within_1 * 100)}%` : '–'} icon={<Activity className="h-5 w-5" aria-hidden />} />
          <Stat label="CC correlation (per file)" value={r.cc_correlation_per_file ?? '–'} hint="Pearson r, 1.0 is perfect" tone="sky" />
          <Stat label="MI correlation (per file)" value={r.mi_correlation_per_file ?? '–'} hint={`mean |difference| ${r.mean_abs_mi_difference}`} tone="amber" />
        </div>
        <Card pad={false}><div className="p-5 pb-3"><CardTitle>Radon {r.radon_version} vs custom engine (largest CC differences first)</CardTitle></div>
          <div className="overflow-x-auto scroll-thin max-h-[420px]"><table className="w-full min-w-[720px]"><thead className="sticky top-0"><tr><th className="th">File</th><th className="th text-right">CC (ours)</th><th className="th text-right">CC (Radon)</th><th className="th text-right">MI (ours)</th><th className="th text-right">MI (Radon)</th><th className="th text-right">SLOC (ours)</th><th className="th text-right">SLOC (Radon)</th></tr></thead>
            <tbody>{r.files.map((x: any) => <tr key={x.path}><td className="td font-mono text-xs">{x.path}</td><td className="td text-right tabular-nums">{x.our_cc}</td><td className="td text-right tabular-nums">{x.radon_cc}</td><td className="td text-right tabular-nums">{x.our_mi}</td><td className="td text-right tabular-nums">{x.radon_mi}</td><td className="td text-right tabular-nums">{x.our_sloc}</td><td className="td text-right tabular-nums">{x.radon_sloc}</td></tr>)}</tbody></table></div>
          <p className="text-xs text-slate-600 px-5 py-3 border-t border-slate-100">{r.note}</p></Card>
      </>)}
      <Card><CardTitle>Flake8 (style and static errors)</CardTitle>
        {!f.available ? <p className="text-sm text-amber-900">Flake8 is not installed. Run <code className="font-mono">{f.install}</code>.</p> : f.error ? <ErrorNote error={f.error} /> : (
          <div><p className="text-sm text-slate-700 mb-3"><b>{f.total_violations}</b> findings from <code className="font-mono">{f.command}</code></p>
            <BarRows rows={f.by_code.map((c: any) => ({ label: `${c.code} ${c.message}`, value: c.count }))} tone="#F59E0B" /></div>)}
      </Card>
    </div>
  )
}

function RankingTab() {
  const { data, error, loading, reload } = useAsync(() => api.evaluation(), [])
  if (loading) return <Skeleton className="h-80" />
  if (error || !data) return <ErrorNote error={error} onRetry={reload} />
  const cols: [string, string][] = [['precision_at_3', 'Precision@3'], ['recall_at_3', 'Recall@3'], ['mrr', 'MRR'], ['map', 'MAP'], ['ndcg_at_5', 'NDCG@5']]
  return (
    <div className="space-y-6">
      <Card><CardTitle icon={<FlaskConical className="h-4 w-4 text-brand-600" aria-hidden />}>Ranking quality: three methods, identical data</CardTitle>
        <p className="text-sm text-slate-700 mb-5">{data.dataset.jobs} jobs × {data.dataset.candidates} resumes = {data.dataset.pairs} pairs with hand-assigned relevance labels ({data.dataset.labelled_relevant} relevant pairs). Every number below is computed on request in {data.runtime_ms} ms.</p>
        <div className="overflow-x-auto scroll-thin"><table className="w-full min-w-[640px]"><thead><tr><th className="th">Method</th>{cols.map(([, l]) => <th key={l} className="th text-right">{l}</th>)}</tr></thead>
          <tbody>{data.summary.map((r: any) => { const best = (k: string) => Math.max(...data.summary.map((x: any) => x[k])) === r[k]; return <tr key={r.method}><td className="td font-bold text-slate-900">{r.method}</td>{cols.map(([k]) => <td key={k} className={cx('td text-right tabular-nums', best(k) && 'font-extrabold text-emerald-700')}>{r[k].toFixed(3)}</td>)}</tr> })}</tbody></table></div>
        <p className="text-xs text-slate-600 mt-3">Bold green marks the best score in each column. {data.note}</p></Card>
      <div className="grid lg:grid-cols-3 gap-6">
        {data.summary.map((r: any) => <Card key={r.method}><CardTitle>{r.method}</CardTitle><BarRows max={1} rows={cols.map(([k, l]) => ({ label: l, value: r[k], note: r[k].toFixed(3) }))} tone={r.method.startsWith('SkillLens') ? '#5B3DE0' : '#94A3B8'} /></Card>)}
      </div>
    </div>
  )
}

function HealthTab() {
  const { data, error, loading, reload } = useAsync(() => api.health(), [])
  if (loading) return <Skeleton className="h-48" />
  if (error || !data) return <ErrorNote error={error} onRetry={reload} />
  return (
    <div className="space-y-6">
      <div className="flex justify-end"><button className="btn-secondary" onClick={reload}><RefreshCw className="h-4 w-4" aria-hidden />Refresh</button></div>
      <div className="grid sm:grid-cols-2 xl:grid-cols-4 gap-4">
        <Stat label="Average API latency" value={`${data.avg_ms} ms`} hint={`${data.samples} recent requests`} icon={<Activity className="h-5 w-5" aria-hidden />} />
        <Stat label="p95 latency" value={`${data.p95_ms} ms`} hint={`median ${data.p50_ms} ms · max ${data.max_ms} ms`} icon={<Gauge className="h-5 w-5" aria-hidden />} tone="amber" />
        <Stat label="Requests served" value={data.total_requests} hint={`${data.server_errors} server errors`} icon={<MousePointerClick className="h-5 w-5" aria-hidden />} tone="sky" />
        <Stat label="Backend memory" value={data.memory_mb != null ? `${data.memory_mb} MB` : 'n/a'} hint={`Uptime ${Math.floor(data.uptime_s / 60)} min${data.cpu_percent != null ? ` · CPU ${data.cpu_percent}%` : ''}`} icon={<Boxes className="h-5 w-5" aria-hidden />} tone="green" />
      </div>
      <p className="text-xs text-slate-600">Measured by middleware inside the running backend. Values reset when the server restarts.</p>
    </div>
  )
}

function Overview({ go }: { go: (t: Tab) => void }) {
  const code = useAsync(() => api.codebase(), []); const ux = useAsync(() => api.uxSummary(), []); const ev = useAsync(() => api.evaluation(), [])
  const sl = ev.data?.summary?.find((x: any) => x.method.startsWith('SkillLens'))
  return (
    <div className="space-y-6">
      <div className="grid sm:grid-cols-2 xl:grid-cols-4 gap-4">
        <Stat label="Maintainability index" value={code.data ? code.data.summary.maintainability_index : '–'} hint={code.data ? `Rank ${code.data.summary.mi_rank}` : ''} icon={<Gauge className="h-5 w-5" aria-hidden />} tone="green" />
        <Stat label="Avg. cyclomatic complexity" value={code.data ? code.data.summary.avg_cc : '–'} icon={<Activity className="h-5 w-5" aria-hidden />} tone="amber" />
        <Stat label="UX score" value={ux.data?.ux_score ?? '–'} hint={ux.data ? `${ux.data.sessions} sessions · SUS ${ux.data.sus.mean ?? 'n/a'}` : ''} icon={<MousePointerClick className="h-5 w-5" aria-hidden />} />
        <Stat label="Ranking NDCG@5" value={sl ? sl.ndcg_at_5.toFixed(3) : '–'} hint="SkillLens on labelled set" icon={<FlaskConical className="h-5 w-5" aria-hidden />} tone="sky" />
      </div>
      <div className="grid lg:grid-cols-2 gap-6">
        <Card><CardTitle icon={<Sigma className="h-4 w-4 text-brand-600" aria-hidden />}>Software metrics tool</CardTitle><p className="text-sm text-slate-700">Measures the platform's own code with a custom AST engine that is cross-validated against Radon and Flake8: size, McCabe complexity, Halstead, maintainability index, Chidamber and Kemerer OO metrics, coupling and duplication. Ranking quality is benchmarked against two baselines on a labelled dataset.</p><div className="flex gap-2 mt-4"><button className="btn-primary" onClick={() => go('metrics')}>Open code metrics</button><button className="btn-secondary" onClick={() => go('ranking')}>Ranking evaluation</button></div></Card>
        <Card><CardTitle icon={<MousePointerClick className="h-4 w-4 text-brand-600" aria-hidden />}>UI/UX evaluation tool</CardTitle><p className="text-sm text-slate-700">Audits every page for WCAG accessibility and web vitals, records task success and time-on-task while people use the app, and collects System Usability Scale and Nielsen heuristic ratings.</p><div className="mt-4"><button className="btn-primary" onClick={() => go('ux')}>Open UX lab</button></div></Card>
      </div>
      <Card><CardTitle>Why this matters for hiring software</CardTitle><p className="text-sm text-slate-700 max-w-3xl">A hiring platform is only useful if recruiters trust its numbers and candidates can complete tasks without friction. The metrics tool keeps the code maintainable and the ranking honest; the UX tool keeps the interface measurable, accessible and improvable.</p></Card>
    </div>
  )
}

export default function QualityLab({ session }: { session: Session }) {
  const [tab, setTab] = useState<Tab>('overview')
  return (
    <div>
      <PageHeader title="Quality Lab" subtitle="Engineering measurements for SkillLens: software metrics and UI/UX evaluation, computed on the running system." />
      <div className="mb-6 overflow-x-auto"><Tabs label="Quality Lab sections" value={tab} onChange={setTab} tabs={[{ id: 'overview', label: 'Overview' }, { id: 'results', label: 'Before vs after' }, { id: 'metrics', label: 'Code metrics' }, { id: 'validation', label: 'Tool validation' }, { id: 'ranking', label: 'Ranking evaluation' }, { id: 'ux', label: 'UX lab' }, { id: 'health', label: 'Runtime health' }]} /></div>
      {tab === 'overview' && <Overview go={setTab} />}
      {tab === 'results' && <ResultsTab />}
      {tab === 'metrics' && <MetricsTab />}
      {tab === 'validation' && <ValidationTab />}
      {tab === 'ranking' && <RankingTab />}
      {tab === 'ux' && <UxLab session={session} />}
      {tab === 'health' && <HealthTab />}
    </div>
  )
}
