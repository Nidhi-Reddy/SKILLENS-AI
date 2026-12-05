import React, { useState } from 'react'
import { Building2, CheckCircle2, MapPin, Search, Wallet } from 'lucide-react'
import { api, ApiError, RecommendedJob, JobSummary } from '../../lib/api'
import { taskEnd, taskStart } from '../../lib/telemetry'
import { Badge, Card, Empty, ErrorNote, Modal, PageHeader, Ring, Skeleton, useAsync, useToast } from '../../components/ui'

export default function Jobs() {
  const { data, error, loading, reload, setData } = useAsync(async () => { const [rec, all] = await Promise.all([api.recommendedJobs(), api.listJobs()]); return { rec, all } }, [])
  const [q, setQ] = useState(''); const [sel, setSel] = useState<RecommendedJob | null>(null); const [busy, setBusy] = useState(false); const toast = useToast()
  if (loading) return <div className="space-y-4"><Skeleton className="h-10 w-60" /><Skeleton className="h-28" /><Skeleton className="h-28" /></div>
  if (error || !data) return <ErrorNote error={error} onRetry={reload} />
  const meta: Record<string, JobSummary> = Object.fromEntries(data.all.map(j => [j.id, j]))
  const list = data.rec.filter(j => (j.title + j.company + j.location + j.required_skills.join(' ')).toLowerCase().includes(q.toLowerCase()))

  const apply = async (j: RecommendedJob) => {
    setBusy(true); taskStart('apply_to_job')
    try { await api.apply(j.job_id); taskEnd('apply_to_job', true); toast.push('success', `Applied to ${j.title}. Track it in your Job Tracker.`); setData({ ...data, rec: data.rec.map(x => x.job_id === j.job_id ? { ...x, applied: true } : x) }); setSel(s => s && { ...s, applied: true }) }
    catch (e) { taskEnd('apply_to_job', false); toast.push('error', e instanceof ApiError ? e.message : 'Could not apply') } finally { setBusy(false) }
  }

  return (
    <div>
      <PageHeader title="Jobs" subtitle="Ranked by how well your evidence matches each role. Apply here and the recruiter sees your verified proof." />
      <div className="relative max-w-md mb-5"><Search className="h-4 w-4 absolute left-3 top-3 text-slate-500" aria-hidden /><input className="input !pl-9" aria-label="Search jobs" placeholder="Search by title, company, location or skill" value={q} onChange={e => setQ(e.target.value)} /></div>
      {!list.length ? <Card><Empty title="No jobs found" body="Try a different search." /></Card> : (
        <ul className="space-y-4">
          {list.map(j => (
            <li key={j.job_id}>
              <Card className="flex flex-wrap items-center gap-5">
                <Ring value={j.fit_score} size={72} stroke={8} tone={j.fit_score >= 70 ? 'green' : j.fit_score >= 45 ? 'brand' : 'amber'} label="Match" />
                <div className="flex-1 min-w-[240px]">
                  <h2 className="font-extrabold text-slate-900 text-lg">{j.title}</h2>
                  <p className="text-sm text-slate-600 flex flex-wrap gap-x-4 gap-y-1 mt-1"><span className="inline-flex items-center gap-1"><Building2 className="h-3.5 w-3.5" aria-hidden />{j.company}</span><span className="inline-flex items-center gap-1"><MapPin className="h-3.5 w-3.5" aria-hidden />{j.location}</span>{meta[j.job_id]?.salary_range && <span className="inline-flex items-center gap-1"><Wallet className="h-3.5 w-3.5" aria-hidden />{meta[j.job_id].salary_range}</span>}</p>
                  <div className="flex flex-wrap gap-1.5 mt-2.5">{j.required_skills.slice(0, 7).map(s => <Badge key={s} tone="neutral">{s}</Badge>)}</div>
                </div>
                <div className="flex flex-col gap-2 w-40">
                  {j.applied ? <Badge tone="green" className="justify-center py-2"><CheckCircle2 className="h-3.5 w-3.5" aria-hidden />Applied</Badge> : <button className="btn-primary" onClick={() => setSel(j)}>View and apply</button>}
                  <a className="btn-secondary btn-sm" href={`#/c/report?job=${j.job_id}`}>Gap report</a>
                </div>
              </Card>
            </li>
          ))}
        </ul>
      )}
      <Modal open={!!sel} onClose={() => setSel(null)} title={sel?.title || ''} wide>
        {sel && (
          <div className="space-y-5">
            <p className="text-sm text-slate-600">{sel.company} · {sel.location} · {sel.employment_type}</p>
            <p className="text-sm text-slate-800 leading-relaxed">{meta[sel.job_id]?.description}</p>
            <div><p className="text-sm font-bold text-slate-900 mb-2">Why this match</p><ul className="space-y-1.5">{sel.explanation_bullets.map(b => <li key={b} className="text-sm text-slate-700">{b}</li>)}</ul></div>
            <div className="flex justify-end gap-2 pt-2 border-t border-slate-100"><a className="btn-secondary" href={`#/c/report?job=${sel.job_id}`}>See full gap report</a><button className="btn-primary" disabled={busy || sel.applied} onClick={() => apply(sel)}>{sel.applied ? 'Applied' : busy ? 'Applying…' : 'Apply with my evidence'}</button></div>
          </div>
        )}
      </Modal>
    </div>
  )
}
