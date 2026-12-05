import React, { useEffect, useState } from 'react'
import { ArrowDownRight, ArrowUpRight, ExternalLink, Info, ListOrdered } from 'lucide-react'
import { api, ImpactReport, ReqRow } from '../../lib/api'
import { Route } from '../../lib/router'
import { taskEnd, taskStart } from '../../lib/telemetry'
import { Badge, Card, CardTitle, Empty, ErrorNote, PageHeader, Ring, Skeleton, SourceTag, StatusPill, useAsync, cx } from '../../components/ui'

const TILES: { k: string; label: string; cls: string }[] = [
  { k: 'VERIFIED', label: 'Verified', cls: 'border-emerald-200 bg-emerald-50 text-emerald-900' }, { k: 'SUPPORTED', label: 'Supported', cls: 'border-sky-200 bg-sky-50 text-sky-900' },
  { k: 'PARTIAL', label: 'Partial', cls: 'border-amber-200 bg-amber-50 text-amber-900' }, { k: 'INSUFFICIENT', label: 'Insufficient', cls: 'border-amber-200 bg-amber-50 text-amber-900' },
  { k: 'MISSING', label: 'Missing', cls: 'border-rose-200 bg-rose-50 text-rose-900' },
]

function Impact({ r }: { r: ReqRow }) {
  if (!r.impact) return <span className="text-xs text-slate-600">Already verified</span>
  const i = r.impact; const up = i.rank_after < i.rank_before
  return (
    <div className="text-xs">
      <p className="font-bold text-slate-900 flex items-center gap-1">{i.fit_delta > 0 ? <ArrowUpRight className="h-3.5 w-3.5 text-emerald-600" aria-hidden /> : <ArrowDownRight className="h-3.5 w-3.5 text-slate-500" aria-hidden />}+{i.fit_delta} pts</p>
      <p className="text-slate-600">{up ? `Rank ${i.rank_before} → ${i.rank_after}` : `Rank stays ${i.rank_before}`}</p>
    </div>
  )
}

export default function GapReport({ route }: { route: Route }) {
  const jobsQ = useAsync(() => api.recommendedJobs(), [])
  const profileQ = useAsync(() => api.profile(), [])
  const [jobId, setJobId] = useState<string>(route.query.get('job') || '')
  const [report, setReport] = useState<ImpactReport | null>(null); const [err, setErr] = useState<string | null>(null); const [busy, setBusy] = useState(false)

  useEffect(() => { if (!jobId && jobsQ.data?.length) setJobId(jobsQ.data[0].job_id) }, [jobsQ.data, jobId])
  useEffect(() => {
    if (!jobId || !profileQ.data?.id || !profileQ.data.skills.length) return
    setBusy(true); setErr(null); taskStart('run_skill_gap_report')
    api.report(profileQ.data.id, jobId).then(r => { setReport(r); taskEnd('run_skill_gap_report', true) }).catch(e => { setErr(e.message); taskEnd('run_skill_gap_report', false) }).finally(() => setBusy(false))
  }, [jobId, profileQ.data])

  if (jobsQ.loading || profileQ.loading) return <div className="space-y-4"><Skeleton className="h-10 w-80" /><Skeleton className="h-56" /><Skeleton className="h-80" /></div>
  if (profileQ.error || jobsQ.error) return <ErrorNote error={profileQ.error || jobsQ.error} />
  const profile = profileQ.data!, jobs = jobsQ.data || []
  if (!profile.skills.length) return <><PageHeader title="Skill Gap Report" /><Card><Empty title="Upload a resume first" body="The report compares each job requirement with the evidence found in your resume." action={<a className="btn-primary" href="#/c/resume">Upload resume</a>} /></Card></>

  const open = report?.requirements.filter(r => r.status !== 'VERIFIED') || []
  return (
    <div>
      <PageHeader title="Skill Gap Report" subtitle="Each requirement is checked against your evidence. Impact numbers are simulated estimates inside the current candidate pool, not predictions of a hiring decision."
        actions={<div><label className="sr-only" htmlFor="job-select">Choose a job</label><select id="job-select" className="input min-w-[260px]" value={jobId} onChange={e => { setJobId(e.target.value); route.setQuery('job', e.target.value) }}>{jobs.map(j => <option key={j.job_id} value={j.job_id}>{j.title} · {j.company}</option>)}</select></div>} />
      <ErrorNote error={err} />
      {busy && !report && <Skeleton className="h-64" />}
      {report && (
        <div className={cx('space-y-6', busy && 'opacity-60')}>
          <Card>
            <div className="grid lg:grid-cols-[auto_1fr_1fr] gap-8 items-center">
              <Ring value={report.fit_score} sub="match" tone={report.fit_score >= 70 ? 'green' : report.fit_score >= 45 ? 'brand' : 'amber'} />
              <div>
                <h2 className="text-lg font-extrabold text-slate-900">{report.job.title}</h2>
                <p className="text-sm text-slate-600">{report.job.location}</p>
                <p className="text-sm text-slate-800 mt-3">You rank <b>{report.rank}</b> of <b>{report.pool_size}</b> candidates for this role.</p>
                <div className="grid grid-cols-5 gap-2 mt-4">{TILES.map(t => <div key={t.k} className={cx('rounded-lg border px-2 py-2 text-center', t.cls)}><p className="text-xl font-extrabold leading-none">{report.counts[t.k] || 0}</p><p className="text-[11px] font-semibold mt-1">{t.label}</p></div>)}</div>
              </div>
              <div className="space-y-3">
                {report.best_next_step ? <div className="rounded-lg bg-brand-50 border border-brand-100 p-4"><p className="text-xs font-semibold text-brand-700">Highest-impact next step</p><p className="font-bold text-slate-900 mt-0.5">{report.best_next_step.skill}</p><p className="text-sm text-slate-700 mt-1">{report.best_next_step.action}</p><p className="text-xs text-slate-600 mt-2">Estimated +{report.best_next_step.fit_delta} match points</p></div> : <div className="rounded-lg bg-emerald-50 border border-emerald-200 p-4 text-sm font-semibold text-emerald-900">Every requirement is verified. You are ready to apply.</div>}
                {open.length > 0 && <p className="text-sm text-slate-700">If you resolved all {open.length} open requirements, your match could reach about <b>{report.if_all_resolved.fit_after}%</b> (rank {report.if_all_resolved.rank_after}). That is an estimate, not a promise.</p>}
              </div>
            </div>
          </Card>

          <Card pad={false}>
            <div className="p-5 pb-3"><CardTitle>Requirement-by-requirement evidence</CardTitle></div>
            <div className="overflow-x-auto scroll-thin">
              <table className="w-full min-w-[860px]"><caption className="sr-only">Job requirements with evidence status, recommended action and estimated impact</caption>
                <thead><tr><th className="th">Requirement</th><th className="th">Evidence status</th><th className="th">What we found</th><th className="th">Recommended action</th><th className="th">Estimated impact</th></tr></thead>
                <tbody>
                  {report.requirements.map(r => (
                    <tr key={r.skill}>
                      <td className="td w-44"><p className="font-bold text-slate-900">{r.skill}</p><div className="flex gap-1 mt-1"><Badge tone={r.required ? 'brand' : 'neutral'}>{r.required ? 'Required' : 'Nice to have'}</Badge></div></td>
                      <td className="td w-36"><StatusPill status={r.status} /><p className="text-xs text-slate-600 mt-1.5">Level {Math.round(r.proficiency * 100)}% of {Math.round(r.min_proficiency * 100)}% needed</p></td>
                      <td className="td max-w-[280px]">{r.evidence[0] ? <><SourceTag type={r.evidence[0].source_type} /><p className="text-sm text-slate-700 mt-1.5 line-clamp-3">{r.evidence[0].text}</p></> : r.related_skills.length ? <p className="text-sm text-slate-700">Related: {r.related_skills.join(', ')}</p> : <p className="text-sm text-slate-600">No evidence found</p>}</td>
                      <td className="td max-w-[280px]"><p className="text-sm text-slate-800">{r.recommended_action}</p>
                        {r.status !== 'VERIFIED' && <div className="flex gap-2 mt-2"><a className="btn-primary btn-sm" href={`#/c/academy?skill=${encodeURIComponent(r.skill)}`}>Take assessment</a>{(r.status === 'PARTIAL' || r.status === 'MISSING') && <a className="btn-secondary btn-sm" href="#/c/resume">Add evidence</a>}</div>}</td>
                      <td className="td w-32"><Impact r={r} /></td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            <p className="flex items-start gap-2 text-xs text-slate-600 px-5 py-3 border-t border-slate-100"><Info className="h-4 w-4 shrink-0" aria-hidden />{report.disclaimer}</p>
          </Card>

          {open.length > 0 && (
            <Card>
              <CardTitle icon={<ListOrdered className="h-4 w-4 text-brand-600" aria-hidden />}>Your learning plan for this role</CardTitle>
              <ol className="space-y-4">
                {open.map((r, i) => (
                  <li key={r.skill} className="flex gap-4">
                    <div className="h-8 w-8 rounded-full bg-brand-600 text-white text-sm font-bold flex items-center justify-center shrink-0">{i + 1}</div>
                    <div className="flex-1 min-w-0">
                      <div className="flex items-center gap-2 flex-wrap"><p className="font-bold text-slate-900">{r.skill}</p><StatusPill status={r.status} />{r.prerequisites.length > 0 && <span className="text-xs text-slate-600">Builds on {r.prerequisites.join(', ')}</span>}</div>
                      <div className="flex flex-wrap gap-2 mt-2">
                        <a className="btn-primary btn-sm" href={`#/c/academy?skill=${encodeURIComponent(r.skill)}`}>Practice in Academy</a>
                        {r.resources.map(x => <a key={x.url} className="btn-secondary btn-sm" href={x.url} target="_blank" rel="noopener noreferrer">{x.title}<ExternalLink className="h-3 w-3" aria-hidden /></a>)}
                      </div>
                    </div>
                  </li>
                ))}
              </ol>
            </Card>
          )}
        </div>
      )}
    </div>
  )
}
