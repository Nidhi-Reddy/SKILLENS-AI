import React, { useEffect, useState } from 'react'
import { Plus, Sparkles, Trash2, Users } from 'lucide-react'
import { api, ApiError, JdRequirement, RecJob } from '../../lib/api'
import { Route } from '../../lib/router'
import { taskEnd, taskStart } from '../../lib/telemetry'
import { Badge, Card, Empty, ErrorNote, Field, Modal, PageHeader, Skeleton, Spinner, useAsync, useToast } from '../../components/ui'

const blankForm = { title: '', department: 'Engineering', location: 'Remote', employment_type: 'Full-time', salary_range: '', experience_years: 2, description: '' }

export default function RecruiterJobs({ route }: { route?: Route }) {
  const { data, error, loading, reload } = useAsync(() => api.myJobs(), [])
  const [open, setOpen] = useState(false); const [step, setStep] = useState<1 | 2>(1); const [form, setForm] = useState(blankForm); const [reqs, setReqs] = useState<JdRequirement[]>([])
  const [busy, setBusy] = useState(false); const [err, setErr] = useState<string | null>(null); const [newSkill, setNewSkill] = useState(''); const toast = useToast()
  useEffect(() => { if (new URLSearchParams(window.location.hash.split('?')[1] || '').get('new')) setOpen(true) }, [route])

  const close = () => { setOpen(false); setStep(1); setForm(blankForm); setReqs([]); setErr(null) }
  const analyze = async () => {
    setBusy(true); setErr(null); taskStart('analyze_job_description')
    try {
      const r = await api.analyzeJd(form.description)
      setReqs(r.requirements); setForm(f => ({ ...f, title: f.title || r.title_guess, experience_years: r.experience_years ?? f.experience_years })); setStep(2); taskEnd('analyze_job_description', true)
    } catch (e) { taskEnd('analyze_job_description', false); setErr(e instanceof ApiError ? e.message : 'Analysis failed') } finally { setBusy(false) }
  }
  const publish = async () => {
    setBusy(true); setErr(null)
    try {
      await api.createJob({ title: form.title, department: form.department, location: form.location, employment_type: form.employment_type, salary_range: form.salary_range || 'Not disclosed', experience_years: form.experience_years, raw_description: form.description,
        required_skills: reqs.map(r => ({ name: r.name, category: r.category, importance: r.importance, minimum_proficiency: r.minimum_proficiency, is_required: r.is_required })) })
      toast.push('success', 'Job published. Candidates can now apply.'); close(); reload()
    } catch (e) { setErr(e instanceof ApiError ? e.message : 'Could not publish') } finally { setBusy(false) }
  }
  const patch = (i: number, p: Partial<JdRequirement>) => setReqs(reqs.map((r, k) => k === i ? { ...r, ...p } : r))
  const addReq = () => { const n = newSkill.trim(); if (n && !reqs.some(r => r.name.toLowerCase() === n.toLowerCase())) setReqs([...reqs, { name: n, category: 'Technical Skills', importance: 0.7, minimum_proficiency: 0.55, is_required: true }]); setNewSkill('') }

  if (loading) return <Skeleton className="h-72" />
  if (error || !data) return <ErrorNote error={error} onRetry={reload} />
  return (
    <div>
      <PageHeader title="Jobs" subtitle="Paste a job description and SkillLens turns it into structured requirements you can edit before publishing." actions={<button className="btn-primary" onClick={() => setOpen(true)}><Plus className="h-4 w-4" aria-hidden />Create job</button>} />
      {!data.length ? <Card><Empty title="No jobs yet" body="Create your first job to start matching candidates by evidence." action={<button className="btn-primary" onClick={() => setOpen(true)}>Create job</button>} /></Card> : (
        <ul className="space-y-4">{data.map((j: RecJob) => (
          <li key={j.id}><Card className="flex flex-wrap items-center gap-5">
            <div className="flex-1 min-w-[260px]"><div className="flex items-center gap-2 flex-wrap"><h2 className="text-lg font-extrabold text-slate-900">{j.title}</h2><Badge tone={j.status === 'ACTIVE' ? 'green' : 'neutral'}>{j.status.charAt(0) + j.status.slice(1).toLowerCase()}</Badge></div>
              <p className="text-sm text-slate-600 mt-0.5">{j.location} · {j.employment_type} · {j.salary_range}</p>
              <div className="flex flex-wrap gap-1.5 mt-2.5">{j.required_skills.slice(0, 8).map(s => <Badge key={s.name} tone={s.is_required ? 'brand' : 'neutral'}>{s.name}</Badge>)}</div></div>
            <div className="text-center px-3"><p className="text-2xl font-extrabold text-slate-900 flex items-center gap-1.5"><Users className="h-5 w-5 text-slate-500" aria-hidden />{j.applicants}</p><p className="text-xs text-slate-600">applicants</p></div>
            <div className="flex flex-col gap-2"><a className="btn-primary btn-sm" href={`#/r/matching?job=${j.id}`}>Match candidates</a><a className="btn-secondary btn-sm" href={`#/r/pipeline?job=${j.id}`}>Pipeline</a>
              <button className="btn-ghost btn-sm" onClick={async () => { await api.setJobStatus(j.id, j.status === 'ACTIVE' ? 'ARCHIVED' : 'ACTIVE'); reload() }}>{j.status === 'ACTIVE' ? 'Archive' : 'Reactivate'}</button></div>
          </Card></li>))}</ul>
      )}

      <Modal open={open} onClose={close} title={step === 1 ? 'Create a job: describe the role' : 'Review requirements'} wide>
        {step === 1 ? (
          <div className="space-y-4">
            <div className="grid sm:grid-cols-2 gap-4"><Field label="Job title" htmlFor="jt"><input id="jt" className="input" value={form.title} onChange={e => setForm({ ...form, title: e.target.value })} placeholder="e.g. Backend Engineer" /></Field><Field label="Location" htmlFor="jl"><input id="jl" className="input" value={form.location} onChange={e => setForm({ ...form, location: e.target.value })} /></Field></div>
            <div className="grid sm:grid-cols-3 gap-4"><Field label="Department" htmlFor="jd"><input id="jd" className="input" value={form.department} onChange={e => setForm({ ...form, department: e.target.value })} /></Field><Field label="Type" htmlFor="jty"><select id="jty" className="input" value={form.employment_type} onChange={e => setForm({ ...form, employment_type: e.target.value })}><option>Full-time</option><option>Part-time</option><option>Contract</option><option>Internship</option></select></Field><Field label="Salary range" htmlFor="js"><input id="js" className="input" value={form.salary_range} onChange={e => setForm({ ...form, salary_range: e.target.value })} placeholder="Optional" /></Field></div>
            <Field label="Job description" htmlFor="jdesc" hint="Include a Requirements section and, optionally, a Nice to have section. SkillLens separates the two."><textarea id="jdesc" className="input !py-2 min-h-[200px]" value={form.description} onChange={e => setForm({ ...form, description: e.target.value })} /></Field>
            <ErrorNote error={err} />
            <div className="flex justify-end gap-2"><button className="btn-ghost" onClick={close}>Cancel</button><button className="btn-primary" disabled={busy || form.description.trim().length < 40} onClick={analyze}>{busy ? <Spinner className="h-4 w-4 !text-white" /> : <><Sparkles className="h-4 w-4" aria-hidden />Extract requirements</>}</button></div>
          </div>
        ) : (
          <div className="space-y-4">
            <p className="text-sm text-slate-700">We found {reqs.length} requirements. Adjust how important each is and the proficiency you expect. Candidates are ranked using these weights.</p>
            <div className="overflow-x-auto scroll-thin"><table className="w-full min-w-[620px]"><caption className="sr-only">Extracted requirements</caption><thead><tr><th className="th">Skill</th><th className="th">Required</th><th className="th">Importance</th><th className="th">Expected level</th><th className="th"><span className="sr-only">Remove</span></th></tr></thead>
              <tbody>{reqs.map((r, i) => (<tr key={r.name}><td className="td font-bold text-slate-900">{r.name}</td>
                <td className="td"><input type="checkbox" className="h-4 w-4 accent-brand-600" aria-label={`${r.name} is required`} checked={r.is_required} onChange={e => patch(i, { is_required: e.target.checked })} /></td>
                <td className="td"><input type="range" min={0.3} max={1} step={0.05} aria-label={`${r.name} importance`} value={r.importance} onChange={e => patch(i, { importance: Number(e.target.value) })} className="accent-brand-600" /> <span className="text-xs text-slate-600">{Math.round(r.importance * 100)}%</span></td>
                <td className="td"><input type="range" min={0.3} max={0.95} step={0.05} aria-label={`${r.name} expected level`} value={r.minimum_proficiency} onChange={e => patch(i, { minimum_proficiency: Number(e.target.value) })} className="accent-brand-600" /> <span className="text-xs text-slate-600">{Math.round(r.minimum_proficiency * 100)}%</span></td>
                <td className="td"><button className="btn-ghost btn-sm !px-2" aria-label={`Remove ${r.name}`} onClick={() => setReqs(reqs.filter((_, k) => k !== i))}><Trash2 className="h-4 w-4" aria-hidden /></button></td></tr>))}</tbody></table></div>
            {!reqs.length && <p className="text-sm text-amber-900 bg-amber-50 border border-amber-200 rounded-lg px-3 py-2">No known skills were detected. Add the skills this role needs below.</p>}
            <div className="flex gap-2"><input className="input" aria-label="Add a skill" placeholder="Add a skill" value={newSkill} onChange={e => setNewSkill(e.target.value)} onKeyDown={e => { if (e.key === 'Enter') addReq() }} /><button className="btn-secondary" onClick={addReq}>Add</button></div>
            <ErrorNote error={err} />
            <div className="flex justify-between"><button className="btn-ghost" onClick={() => setStep(1)}>Back</button><button className="btn-primary" disabled={busy || !reqs.length || !form.title.trim()} onClick={publish}>{busy ? <Spinner className="h-4 w-4 !text-white" /> : 'Publish job'}</button></div>
          </div>
        )}
      </Modal>
    </div>
  )
}
