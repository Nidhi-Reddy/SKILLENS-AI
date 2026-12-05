import React, { useEffect, useState } from 'react'
import { api, ApiError, JobApplicant } from '../../lib/api'
import { Route } from '../../lib/router'
import { Avatar, Badge, Card, Empty, ErrorNote, Modal, PageHeader, Skeleton, useAsync, useToast, cx, fmtDate } from '../../components/ui'
import { taskEnd, taskStart } from '../../lib/telemetry'

const COLS = [{ id: 'APPLIED', label: 'Applied', dot: 'bg-brand-500' }, { id: 'SHORTLISTED', label: 'Shortlisted', dot: 'bg-sky-500' }, { id: 'INTERVIEW', label: 'Interview', dot: 'bg-amber-500' }, { id: 'OFFER', label: 'Offer', dot: 'bg-emerald-600' }, { id: 'REJECTED', label: 'Not a fit', dot: 'bg-rose-500' }]

export default function Pipeline({ route }: { route: Route }) {
  const jobs = useAsync(() => api.myJobs(), [])
  const [jobId, setJobId] = useState(route.query.get('job') || '')
  useEffect(() => { if (!jobId && jobs.data?.length) setJobId(jobs.data[0].id) }, [jobs.data, jobId])
  const apps = useAsync(() => (jobId ? api.jobApplications(jobId) : Promise.resolve([] as JobApplicant[])), [jobId])
  const [note, setNote] = useState<JobApplicant | null>(null); const [text, setText] = useState(''); const [drag, setDrag] = useState<string | null>(null); const toast = useToast()

  if (jobs.loading) return <Skeleton className="h-72" />
  if (jobs.error) return <ErrorNote error={jobs.error} />
  if (!jobs.data?.length) return <><PageHeader title="Pipeline" /><Card><Empty title="No jobs yet" body="Create a job and candidates who apply will move through this pipeline." action={<a className="btn-primary" href="#/r/jobs?new=1">Create job</a>} /></Card></>
  const list = apps.data || []
  const move = async (a: JobApplicant, status: string) => {
    if (a.status === status) return; taskStart('update_application_status')
    apps.setData(list.map(x => x.id === a.id ? { ...x, status } : x))
    try { await api.updateApplication(a.id, status); taskEnd('update_application_status', true) } catch (e) { taskEnd('update_application_status', false); toast.push('error', e instanceof ApiError ? e.message : 'Could not update'); apps.reload() }
  }
  return (
    <div>
      <PageHeader title="Pipeline" subtitle="Move applicants through your stages. Candidates see their status and what would strengthen their application."
        actions={<div><label className="sr-only" htmlFor="pj">Job</label><select id="pj" className="input min-w-[260px]" value={jobId} onChange={e => { setJobId(e.target.value); route.setQuery('job', e.target.value) }}>{jobs.data.map(j => <option key={j.id} value={j.id}>{j.title}</option>)}</select></div>} />
      <ErrorNote error={apps.error} />
      {apps.loading ? <Skeleton className="h-72" /> : !list.length ? <Card><Empty title="No applicants for this job yet" body="Candidates who apply through SkillLens appear here, ranked by fit." /></Card> : (
        <div className="flex gap-4 overflow-x-auto pb-4 scroll-thin">
          {COLS.map(col => {
            const items = list.filter(a => a.status === col.id)
            return (
              <div key={col.id} className={cx('w-[290px] shrink-0 rounded-xl bg-slate-100/70 p-3', drag === col.id && 'bg-brand-50 ring-2 ring-brand-200')} onDragOver={e => { e.preventDefault(); setDrag(col.id) }} onDragLeave={() => setDrag(null)}
                onDrop={e => { e.preventDefault(); setDrag(null); const a = list.find(x => x.id === e.dataTransfer.getData('text/plain')); if (a) void move(a, col.id) }}>
                <div className="flex items-center gap-2 px-1 mb-3"><span className={cx('h-2.5 w-2.5 rounded-full', col.dot)} aria-hidden /><h2 className="text-sm font-bold text-slate-900">{col.label}</h2><span className="text-xs font-semibold text-slate-600">{items.length}</span></div>
                <ul className="space-y-3 min-h-[60px]">{items.map(a => (
                  <li key={a.id} draggable onDragStart={e => e.dataTransfer.setData('text/plain', a.id)}><Card className="!p-4 cursor-grab">
                    <div className="flex items-start gap-3"><Avatar name={a.candidate_name} size={36} /><div className="min-w-0 flex-1"><a href={`#/r/candidate/${a.candidate_id}?job=${jobId}`} className="font-bold text-slate-900 hover:text-brand-700 block truncate">{a.candidate_name}</a><p className="text-xs text-slate-600 truncate">{a.headline || a.email}</p></div>{a.fit_score !== null && <Badge tone={a.fit_score >= 70 ? 'green' : a.fit_score >= 45 ? 'brand' : 'amber'}>{Math.round(a.fit_score)}%</Badge>}</div>
                    {a.counts && <p className="text-xs text-slate-600 mt-2.5"><b className="text-emerald-700">{(a.counts.VERIFIED || 0) + (a.counts.SUPPORTED || 0)}</b> supported · <b className="text-amber-700">{(a.counts.PARTIAL || 0) + (a.counts.INSUFFICIENT || 0)}</b> uncertain · <b className="text-rose-700">{a.counts.MISSING || 0}</b> missing</p>}
                    <p className="text-xs text-slate-500 mt-1">Applied {fmtDate(a.applied_at)}</p>
                    {a.recruiter_notes && <p className="text-xs text-slate-700 bg-slate-50 rounded p-2 mt-2 line-clamp-2">{a.recruiter_notes}</p>}
                    <div className="flex items-center gap-2 mt-3"><label className="sr-only" htmlFor={`m-${a.id}`}>Move {a.candidate_name}</label><select id={`m-${a.id}`} className="input !min-h-[32px] !py-0 text-xs flex-1" value={a.status} onChange={e => void move(a, e.target.value)}>{COLS.map(c => <option key={c.id} value={c.id}>{c.label}</option>)}</select><button className="btn-secondary btn-sm" onClick={() => { setNote(a); setText(a.recruiter_notes || '') }}>Note</button></div>
                  </Card></li>))}</ul>
              </div>)
          })}
        </div>
      )}
      <Modal open={!!note} onClose={() => setNote(null)} title={`Private note: ${note?.candidate_name || ''}`}>
        <p className="text-sm text-slate-600 mb-3">Notes are visible to recruiters only.</p>
        <textarea className="input !py-2 min-h-[120px]" aria-label="Recruiter note" value={text} onChange={e => setText(e.target.value)} />
        <div className="flex justify-end gap-2 mt-4"><button className="btn-ghost" onClick={() => setNote(null)}>Cancel</button><button className="btn-primary" onClick={async () => { if (!note) return; await api.updateApplication(note.id, note.status, text); setNote(null); apps.reload(); toast.push('success', 'Note saved') }}>Save note</button></div>
      </Modal>
    </div>
  )
}
