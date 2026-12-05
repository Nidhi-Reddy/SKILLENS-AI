import React, { useEffect, useState } from 'react'
import { ArrowLeft, FileDown, Github, Linkedin, Mail, Phone } from 'lucide-react'
import { api, ImpactReport } from '../../lib/api'
import { Route } from '../../lib/router'
import { Avatar, Badge, Bar, Card, CardTitle, ErrorNote, PageHeader, Ring, Skeleton, SourceTag, StatusPill, Tabs, useAsync, useToast, cx, pct } from '../../components/ui'

export default function CandidateDetail({ id, route }: { id: string; route: Route }) {
  const { data: p, error, loading } = useAsync(() => api.candidateProfile(id), [id])
  const jobs = useAsync(() => api.myJobs(), [])
  const [tab, setTab] = useState<'fit' | 'evidence' | 'profile' | 'resume'>('fit'); const [jobId, setJobId] = useState(route.query.get('job') || '')
  const [rep, setRep] = useState<ImpactReport | null>(null); const [rErr, setRErr] = useState<string | null>(null); const toast = useToast()
  useEffect(() => { if (!jobId && jobs.data?.length) setJobId(jobs.data[0].id) }, [jobs.data, jobId])
  useEffect(() => { if (jobId) { setRErr(null); api.report(id, jobId).then(setRep).catch(e => { setRErr(e.message); setRep(null) }) } }, [id, jobId])

  if (loading) return <div className="space-y-4"><Skeleton className="h-24" /><Skeleton className="h-80" /></div>
  if (error || !p) return <><a className="btn-ghost mb-4" href="#/r/talent"><ArrowLeft className="h-4 w-4" aria-hidden />Back to search</a><ErrorNote error={error} /></>
  return (
    <div>
      <a className="inline-flex items-center gap-1.5 text-sm font-semibold text-slate-600 hover:text-slate-900 mb-4" href="#/r/talent"><ArrowLeft className="h-4 w-4" aria-hidden />Talent search</a>
      <Card className="mb-6">
        <div className="flex items-start gap-5 flex-wrap">
          <Avatar name={p.name} size={64} />
          <div className="flex-1 min-w-[260px]">
            <h1 className="text-2xl font-extrabold text-slate-900">{p.name}</h1>
            <p className="text-slate-600">{[p.headline, p.total_experience_years ? `${p.total_experience_years} years of experience` : null].filter(Boolean).join(' · ')}</p>
            <div className="flex flex-wrap gap-x-5 gap-y-1.5 mt-3 text-sm text-slate-700">
              {p.email && <a className="inline-flex items-center gap-1.5 hover:text-brand-700" href={`mailto:${p.email}`}><Mail className="h-4 w-4" aria-hidden />{p.email}</a>}
              {p.phone && <span className="inline-flex items-center gap-1.5"><Phone className="h-4 w-4" aria-hidden />{p.phone}</span>}
              {p.links.linkedin && <a className="inline-flex items-center gap-1.5 hover:text-brand-700" target="_blank" rel="noopener noreferrer" href={p.links.linkedin.startsWith('http') ? p.links.linkedin : `https://${p.links.linkedin}`}><Linkedin className="h-4 w-4" aria-hidden />LinkedIn</a>}
              {p.links.github && <a className="inline-flex items-center gap-1.5 hover:text-brand-700" target="_blank" rel="noopener noreferrer" href={p.links.github.startsWith('http') ? p.links.github : `https://${p.links.github}`}><Github className="h-4 w-4" aria-hidden />GitHub</a>}
            </div>
          </div>
          <div className="flex gap-6 items-center"><div className="text-center"><p className="text-2xl font-extrabold text-slate-900">{p.skills.length}</p><p className="text-xs text-slate-600">skills</p></div><div className="text-center"><p className="text-2xl font-extrabold text-emerald-700">{p.verified_count}</p><p className="text-xs text-slate-600">verified</p></div>
            {p.has_resume && <button className="btn-secondary" onClick={() => api.downloadResume(p.id, p.name).catch(e => toast.push('error', e.message))}><FileDown className="h-4 w-4" aria-hidden />Download resume</button>}</div>
        </div>
      </Card>

      <div className="mb-5"><Tabs label="Candidate sections" value={tab} onChange={setTab} tabs={[{ id: 'fit', label: 'Fit for a job' }, { id: 'evidence', label: 'Skill evidence', count: p.skills.length }, { id: 'profile', label: 'Experience & education' }, { id: 'resume', label: 'Resume text' }]} /></div>

      {tab === 'fit' && (
        <div className="space-y-6">
          <div className="flex items-center gap-3 flex-wrap"><label htmlFor="fj" className="text-sm font-semibold text-slate-700">Job</label><select id="fj" className="input max-w-sm" value={jobId} onChange={e => setJobId(e.target.value)}>{(jobs.data || []).map(j => <option key={j.id} value={j.id}>{j.title}</option>)}</select></div>
          <ErrorNote error={rErr} />
          {!jobs.data?.length && <Card><p className="text-sm text-slate-700">Create a job first to compare this candidate's evidence with its requirements.</p></Card>}
          {rep && (<>
            <Card><div className="flex items-center gap-8 flex-wrap">
              <Ring value={rep.fit_score} sub="fit" tone={rep.fit_score >= 70 ? 'green' : rep.fit_score >= 45 ? 'brand' : 'amber'} />
              <div className="flex-1 min-w-[240px]"><p className="text-lg font-extrabold text-slate-900">Rank {rep.rank} of {rep.pool_size} for {rep.job.title}</p>
                <div className="flex flex-wrap gap-2 mt-3">{(['VERIFIED', 'SUPPORTED', 'PARTIAL', 'INSUFFICIENT', 'MISSING'] as const).map(k => <span key={k} className="inline-flex items-center gap-1.5 text-sm"><StatusPill status={k} /><b>{rep.counts[k] || 0}</b></span>)}</div>
                <p className="text-sm text-slate-700 mt-3">If every open requirement were resolved, fit could reach about {rep.if_all_resolved.fit_after}% (rank {rep.if_all_resolved.rank_after}). Simulated estimate only.</p></div>
            </div></Card>
            <Card pad={false}><div className="p-5 pb-3"><CardTitle>Requirements and the evidence behind them</CardTitle></div>
              <div className="overflow-x-auto scroll-thin"><table className="w-full min-w-[760px]"><caption className="sr-only">Requirement evidence for {rep.candidate_name}</caption>
                <thead><tr><th className="th">Requirement</th><th className="th">Status</th><th className="th">Supporting evidence</th><th className="th">Suggested follow-up</th></tr></thead>
                <tbody>{rep.requirements.map(r => (
                  <tr key={r.skill}><td className="td w-44"><p className="font-bold text-slate-900">{r.skill}</p><Badge tone={r.required ? 'brand' : 'neutral'}>{r.required ? 'Required' : 'Preferred'}</Badge></td>
                    <td className="td w-36"><StatusPill status={r.status} /><p className="text-xs text-slate-600 mt-1.5">Level {pct(r.proficiency)} / needs {pct(r.min_proficiency)}</p></td>
                    <td className="td max-w-[320px]">{r.evidence.length ? <ul className="space-y-2">{r.evidence.slice(0, 2).map((e, i) => <li key={i}><SourceTag type={e.source_type} /><p className="text-sm text-slate-700 mt-1 line-clamp-2">{e.text}</p></li>)}</ul> : <span className="text-sm text-slate-600">No evidence found</span>}</td>
                    <td className="td text-sm text-slate-700 max-w-[260px]">{r.status === 'VERIFIED' ? 'None needed.' : r.status === 'SUPPORTED' ? `Ask for a concrete example using ${r.skill}.` : r.status === 'MISSING' ? `Confirm whether ${r.skill} is essential before moving forward.` : `Probe depth in ${r.skill}: ask about a project and trade-offs.`}</td></tr>))}</tbody></table></div></Card>
          </>)}
        </div>
      )}

      {tab === 'evidence' && (
        <Card pad={false}><ul>{p.skills.map(s => (
          <li key={s.name} className="px-5 py-4 border-b border-slate-100 last:border-0">
            <div className="flex items-center gap-3 flex-wrap"><span className="font-bold text-slate-900">{s.name}</span><Badge>{s.category}</Badge><StatusPill status={s.verification_status} /><div className="w-28 ml-auto"><Bar value={s.proficiency * 100} tone={s.verification_status === 'VERIFIED' ? 'green' : 'brand'} /></div><span className="text-xs text-slate-600 w-20 text-right">level {pct(s.proficiency)}</span></div>
            <ul className="mt-2 space-y-1.5">{s.evidence.slice(0, 3).map(e => <li key={e.id} className="flex gap-2 items-start text-sm text-slate-700"><SourceTag type={e.source_type} /><span className="line-clamp-2">{e.text}</span></li>)}</ul>
          </li>))}</ul></Card>
      )}
      {tab === 'profile' && (
        <div className="grid md:grid-cols-2 gap-6">
          <Card><CardTitle>Experience</CardTitle>{p.experience.length ? <ul className="space-y-4">{p.experience.map((e, i) => <li key={i}><p className="font-bold text-slate-900">{e.role}</p><p className="text-sm text-slate-600">{[e.company, e.duration].filter(Boolean).join(' · ')}</p><p className="text-sm text-slate-700 mt-1">{e.description}</p></li>)}</ul> : <p className="text-sm text-slate-600">No experience section found.</p>}</Card>
          <div className="space-y-6"><Card><CardTitle>Education</CardTitle>{p.education.length ? <ul className="space-y-3">{p.education.map((e, i) => <li key={i}><p className="font-bold text-slate-900">{e.degree || e.institution}</p><p className="text-sm text-slate-600">{[e.degree ? e.institution : '', e.year].filter(Boolean).join(' · ')}</p></li>)}</ul> : <p className="text-sm text-slate-600">None found.</p>}</Card>
            <Card><CardTitle>Projects</CardTitle>{p.projects.length ? <ul className="space-y-3">{p.projects.map((x, i) => <li key={i}><p className="font-bold text-slate-900">{x.name}</p><p className="text-sm text-slate-700">{x.description}</p></li>)}</ul> : <p className="text-sm text-slate-600">None found.</p>}</Card></div>
        </div>
      )}
      {tab === 'resume' && <Card><pre className={cx('whitespace-pre-wrap text-sm text-slate-800 font-sans leading-relaxed')}>{p.raw_text || 'No resume text stored.'}</pre></Card>}
    </div>
  )
}
