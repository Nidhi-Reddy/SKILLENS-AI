import React, { useEffect, useState } from 'react'
import { api } from '../../lib/api'
import { Route } from '../../lib/router'
import { Avatar, Card, Empty, ErrorNote, PageHeader, Ring, Skeleton, StatusPill, useAsync } from '../../components/ui'

const DOT: Record<string, string> = { VERIFIED: 'bg-emerald-600', SUPPORTED: 'bg-sky-500', PARTIAL: 'bg-amber-400', INSUFFICIENT: 'bg-orange-500', MISSING: 'bg-rose-500' }
const LABEL: Record<string, string> = { VERIFIED: 'Verified', SUPPORTED: 'Supported', PARTIAL: 'Partial', INSUFFICIENT: 'Insufficient', MISSING: 'Missing' }

export default function Matching({ route }: { route: Route }) {
  const jobs = useAsync(() => api.myJobs(), [])
  const [jobId, setJobId] = useState(route.query.get('job') || '')
  useEffect(() => { if (!jobId && jobs.data?.length) setJobId(jobs.data[0].id) }, [jobs.data, jobId])
  const m = useAsync(() => (jobId ? api.matching(jobId) : Promise.resolve(null)), [jobId])

  if (jobs.loading) return <Skeleton className="h-72" />
  if (jobs.error) return <ErrorNote error={jobs.error} />
  if (!jobs.data?.length) return <><PageHeader title="Job Matching" /><Card><Empty title="Create a job first" body="Matching ranks every candidate in the pool against a job's requirements." action={<a className="btn-primary" href="#/r/jobs?new=1">Create job</a>} /></Card></>
  const d = m.data
  return (
    <div>
      <PageHeader title="Job Matching" subtitle="Candidates ranked by evidence-weighted fit. Each square shows how well a requirement is supported, so uncertain or missing qualifications are visible at a glance."
        actions={<div><label className="sr-only" htmlFor="mj">Job</label><select id="mj" className="input min-w-[260px]" value={jobId} onChange={e => { setJobId(e.target.value); route.setQuery('job', e.target.value) }}>{jobs.data.map(j => <option key={j.id} value={j.id}>{j.title}</option>)}</select></div>} />
      <ErrorNote error={m.error} />
      {m.loading && <Skeleton className="h-80" />}
      {d && !m.loading && (
        <Card pad={false}>
          <div className="px-5 py-4 flex flex-wrap items-center gap-x-5 gap-y-2 border-b border-slate-100"><span className="text-sm font-bold text-slate-900">Legend</span>{Object.keys(LABEL).map(k => <span key={k} className="inline-flex items-center gap-1.5 text-sm text-slate-700"><span className={`h-3.5 w-3.5 rounded ${DOT[k]}`} aria-hidden />{LABEL[k]}</span>)}<span className="inline-flex items-center gap-1.5 text-sm text-slate-700"><span className="h-3.5 w-3.5 rounded border-2 border-slate-300 inline-block" aria-hidden />Preferred skill</span></div>
          <div className="overflow-x-auto scroll-thin">
            <table className="w-full"><caption className="sr-only">Candidates ranked for {d.job.title} with evidence status per requirement</caption>
              <thead><tr><th className="th w-12">#</th><th className="th min-w-[220px]">Candidate</th><th className="th">Fit</th>{d.requirements.map(r => <th key={r.skill} className="th text-center min-w-[78px]" title={r.required ? 'Required' : 'Preferred'}>{r.skill}</th>)}<th className="th" /></tr></thead>
              <tbody>{d.candidates.map(c => (
                <tr key={c.candidate_id} className="hover:bg-slate-50">
                  <td className="td font-extrabold text-slate-900">{c.rank}</td>
                  <td className="td"><a className="flex items-center gap-3" href={`#/r/candidate/${c.candidate_id}?job=${d.job.id}`}><Avatar name={c.name} size={34} /><span><span className="block font-bold text-slate-900 hover:text-brand-700">{c.name}</span><span className="block text-xs text-slate-600">{c.headline || 'Early-career'}{c.years ? ` · ${c.years} yrs` : ''}</span></span></a></td>
                  <td className="td"><Ring value={c.fit_score} size={46} stroke={5} tone={c.fit_score >= 70 ? 'green' : c.fit_score >= 45 ? 'brand' : 'amber'} /></td>
                  {c.cells.map((cell, i) => <td key={cell.skill} className="td text-center"><span className={`inline-block h-5 w-5 rounded ${DOT[cell.status]} ${d.requirements[i].required ? '' : 'ring-2 ring-offset-1 ring-slate-300'}`} title={`${cell.skill}: ${LABEL[cell.status]}`} /><span className="sr-only">{LABEL[cell.status]}</span></td>)}
                  <td className="td"><a className="btn-secondary btn-sm" href={`#/r/candidate/${c.candidate_id}?job=${d.job.id}`}>Evidence</a></td>
                </tr>))}</tbody>
            </table>
          </div>
          {!d.candidates.length && <Empty title="No candidates in the pool" />}
        </Card>
      )}
    </div>
  )
}
