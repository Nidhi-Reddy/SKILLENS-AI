import React, { useEffect, useState } from 'react'
import { api, PoolCandidate } from '../../lib/api'
import { Route } from '../../lib/router'
import { Avatar, Card, Empty, ErrorNote, PageHeader, Ring, Skeleton, StatusPill, useAsync, cx } from '../../components/ui'

export default function Compare({ route }: { route: Route }) {
  const jobs = useAsync(() => api.myJobs(), [])
  const pool = useAsync(() => api.searchCandidates({ limit: 100, sort: 'name' }), [])
  const [jobId, setJobId] = useState(route.query.get('job') || '')
  const [ids, setIds] = useState<string[]>((route.query.get('ids') || '').split(',').filter(Boolean))
  const [res, setRes] = useState<any>(null); const [err, setErr] = useState<string | null>(null); const [busy, setBusy] = useState(false)
  useEffect(() => { if (!jobId && jobs.data?.length) setJobId(jobs.data[0].id) }, [jobs.data, jobId])
  useEffect(() => {
    if (!jobId || ids.length < 2) { setRes(null); return }
    setBusy(true); setErr(null)
    api.compare(jobId, ids).then(setRes).catch(e => setErr(e.message)).finally(() => setBusy(false))
  }, [jobId, ids])
  const toggle = (id: string) => setIds(p => p.includes(id) ? p.filter(x => x !== id) : p.length < 4 ? [...p, id] : p)

  if (jobs.loading || pool.loading) return <Skeleton className="h-72" />
  if (jobs.error || pool.error) return <ErrorNote error={jobs.error || pool.error} />
  if (!jobs.data?.length) return <><PageHeader title="Compare candidates" /><Card><Empty title="Create a job first" action={<a className="btn-primary" href="#/r/jobs?new=1">Create job</a>} /></Card></>
  return (
    <div>
      <PageHeader title="Compare candidates" subtitle="Put two to four candidates side by side against one job, requirement by requirement."
        actions={<div><label className="sr-only" htmlFor="cj">Job</label><select id="cj" className="input min-w-[260px]" value={jobId} onChange={e => setJobId(e.target.value)}>{jobs.data.map(j => <option key={j.id} value={j.id}>{j.title}</option>)}</select></div>} />
      <div className="grid xl:grid-cols-[320px_1fr] gap-6">
        <Card pad={false}><div className="p-4 border-b border-slate-100"><p className="text-sm font-bold text-slate-900">Choose 2 to 4 candidates</p><p className="text-xs text-slate-600">{ids.length} selected</p></div>
          <ul className="max-h-[520px] overflow-y-auto scroll-thin divide-y divide-slate-100">{(pool.data?.items || []).map((c: PoolCandidate) => (
            <li key={c.id}><label className={cx('flex items-center gap-3 px-4 py-3 cursor-pointer hover:bg-slate-50', ids.includes(c.id) && 'bg-brand-50')}><input type="checkbox" className="h-4 w-4 accent-brand-600" checked={ids.includes(c.id)} onChange={() => toggle(c.id)} /><Avatar name={c.name} size={30} /><span className="min-w-0"><span className="block text-sm font-semibold text-slate-900 truncate">{c.name}</span><span className="block text-xs text-slate-600 truncate">{c.headline || `${c.skill_count} skills`}</span></span></label></li>))}</ul></Card>
        <div>
          <ErrorNote error={err} />
          {ids.length < 2 ? <Card><Empty title="Select at least two candidates" body="Tick candidates on the left to see how their evidence compares." /></Card> : busy || !res ? <Skeleton className="h-80" /> : (
            <Card pad={false}><div className="overflow-x-auto scroll-thin"><table className="w-full min-w-[560px]"><caption className="sr-only">Candidate comparison for {res.job.title}</caption>
              <thead><tr><th className="th min-w-[160px]">{res.job.title}</th>{res.candidates.map((c: any) => <th key={c.id} className="th text-center min-w-[160px]"><a href={`#/r/candidate/${c.id}?job=${jobId}`} className="text-slate-900 hover:text-brand-700 font-bold">{c.name}</a></th>)}</tr></thead>
              <tbody>
                <tr><td className="td font-semibold text-slate-700">Fit score</td>{res.candidates.map((c: any) => <td key={c.id} className="td"><div className="flex flex-col items-center"><Ring value={c.fit_score} size={64} stroke={7} tone={c.fit_score >= 70 ? 'green' : c.fit_score >= 45 ? 'brand' : 'amber'} /><span className="text-xs text-slate-600 mt-1">Rank {c.rank} of {c.pool_size}</span></div></td>)}</tr>
                {res.skills.map((s: string) => <tr key={s}><td className="td font-semibold text-slate-900">{s}</td>{res.candidates.map((c: any) => { const cell = res.matrix[c.id]?.[s]; return <td key={c.id} className="td text-center">{cell ? <><StatusPill status={cell.status} /><p className="text-xs text-slate-600 mt-1">level {Math.round(cell.proficiency * 100)}%</p></> : '–'}</td> })}</tr>)}
              </tbody></table></div></Card>
          )}
        </div>
      </div>
    </div>
  )
}
