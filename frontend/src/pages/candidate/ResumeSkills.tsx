import React, { useRef, useState } from 'react'
import { FileText, Plus, ScanText, Search, Trash2, UploadCloud, ChevronDown, GraduationCap, GitBranch, Award, School, Briefcase } from 'lucide-react'
import { api, ApiError, Profile, Skill } from '../../lib/api'
import { taskEnd, taskStart } from '../../lib/telemetry'
import { Badge, Bar, Card, CardTitle, Empty, ErrorNote, Field, Modal, PageHeader, Skeleton, SourceTag, Spinner, StatusPill, useAsync, useToast, cx, pct } from '../../components/ui'
import { BarRows } from '../../components/charts'

function Highlight({ text, term }: { text: string; term: string }) {
  const esc = term.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')
  const parts = text.split(new RegExp(`(${esc})`, 'i'))
  return <>{parts.map((p, i) => p.toLowerCase() === term.toLowerCase() ? <mark key={i} className="bg-brand-100 text-brand-900 rounded px-0.5">{p}</mark> : <span key={i}>{p}</span>)}</>
}

function UploadZone({ onDone, compact }: { onDone: (p: Profile) => void; compact?: boolean }) {
  const [drag, setDrag] = useState(false); const [busy, setBusy] = useState(false); const [err, setErr] = useState<string | null>(null)
  const input = useRef<HTMLInputElement>(null); const toast = useToast()
  const send = async (f: File | undefined) => {
    if (!f) return
    setBusy(true); setErr(null); taskStart('upload_resume')
    try { const p = await api.upload(f); taskEnd('upload_resume', true); toast.push('success', p.skills_found ? `Found ${p.skills_found} skills with evidence.` : 'Resume read, but no technical skills were detected. You can add skills manually.'); onDone(p) }
    catch (e) { taskEnd('upload_resume', false); setErr(e instanceof ApiError ? e.message : 'Upload failed.') } finally { setBusy(false); if (input.current) input.current.value = '' }
  }
  return (
    <div>
      <div onDragOver={e => { e.preventDefault(); setDrag(true) }} onDragLeave={() => setDrag(false)} onDrop={e => { e.preventDefault(); setDrag(false); void send(e.dataTransfer.files[0]) }}
        className={cx('rounded-xl border-2 border-dashed text-center transition-colors', compact ? 'p-5' : 'p-10', drag ? 'border-brand-500 bg-brand-50' : 'border-slate-300 bg-white')}>
        {busy ? <div className="flex flex-col items-center gap-3 py-2"><Spinner className="h-7 w-7" /><p className="text-sm font-semibold text-slate-800">Reading your resume and collecting evidence…</p><p className="text-xs text-slate-600">Scanned files are processed with OCR and can take up to a minute.</p></div> : (
          <>
            <UploadCloud className="h-9 w-9 text-brand-600 mx-auto" aria-hidden />
            <p className="font-bold text-slate-900 mt-3">{compact ? 'Replace your resume' : 'Drop your resume here'}</p>
            <p className="text-sm text-slate-600 mt-1">PDF, DOCX, PNG, JPG or TXT, up to 8 MB. Scanned documents are read with OCR.</p>
            <button className="btn-primary mt-4" onClick={() => input.current?.click()}>Choose file</button>
          </>
        )}
        <input ref={input} type="file" className="sr-only" aria-label="Resume file" accept=".pdf,.docx,.png,.jpg,.jpeg,.txt,.tif,.tiff,.bmp,.webp" onChange={e => void send(e.target.files?.[0])} />
      </div>
      {err && <div className="mt-3"><ErrorNote error={err} /></div>}
    </div>
  )
}

function SkillRow({ skill, onRemove }: { skill: Skill; onRemove: () => void }) {
  const [open, setOpen] = useState(false)
  return (
    <li className="border-b border-slate-100 last:border-0">
      <div className="flex items-center gap-3 px-4 py-3 flex-wrap">
        <button className="flex items-center gap-2 flex-1 min-w-[200px] text-left" onClick={() => setOpen(!open)} aria-expanded={open}>
          <ChevronDown className={cx('h-4 w-4 text-slate-500 transition-transform', open && 'rotate-180')} aria-hidden />
          <span className="font-bold text-slate-900">{skill.name}</span><Badge>{skill.category}</Badge>
        </button>
        <div className="w-28"><div className="flex justify-between text-[11px] font-semibold text-slate-600"><span>Level</span><span>{pct(skill.proficiency)}</span></div><Bar value={skill.proficiency * 100} tone={skill.verification_status === 'VERIFIED' ? 'green' : 'brand'} /></div>
        <div className="w-24 text-xs text-slate-600"><span className="font-semibold text-slate-800">{pct(skill.confidence)}</span> confidence</div>
        <StatusPill status={skill.verification_status} />
        <a className="btn-secondary btn-sm" href={`#/c/academy?skill=${encodeURIComponent(skill.name)}`}><GraduationCap className="h-3.5 w-3.5" aria-hidden />Verify</a>
      </div>
      {open && (
        <div className="px-4 pb-4 pl-11">
          <p className="text-xs font-semibold text-slate-600 mb-2">Evidence behind this skill</p>
          <ul className="space-y-2">
            {skill.evidence.map(e => (
              <li key={e.id} className="rounded-lg border border-slate-200 bg-slate-50 p-3">
                <div className="flex items-center gap-2 mb-1.5"><SourceTag type={e.source_type} /><span className="text-xs text-slate-600">confidence {pct(e.confidence)}</span></div>
                <p className="text-sm text-slate-800 leading-relaxed"><Highlight text={e.text} term={skill.name} /></p>
              </li>
            ))}
            {!skill.evidence.length && <li className="text-sm text-slate-600">No evidence stored.</li>}
          </ul>
          <p className="text-xs text-slate-600 mt-3">Level and confidence are estimates from the resume text. Passing Academy levels replaces them with verified proof.</p>
          <button className="mt-2 inline-flex items-center gap-1.5 text-xs font-semibold text-rose-700 hover:underline" onClick={onRemove}><Trash2 className="h-3.5 w-3.5" aria-hidden />This is wrong, remove it</button>
        </div>
      )}
    </li>
  )
}

export default function ResumeSkills() {
  const { data: profile, error, loading, reload, setData } = useAsync(() => api.profile(), [])
  const [q, setQ] = useState(''); const [cat, setCat] = useState('All'); const [addOpen, setAddOpen] = useState(false)
  const [newName, setNewName] = useState(''); const [newLevel, setNewLevel] = useState('beginner'); const [addErr, setAddErr] = useState<string | null>(null)
  const toast = useToast()

  if (loading) return <div className="space-y-4"><Skeleton className="h-10 w-64" /><Skeleton className="h-72" /></div>
  if (error || !profile) return <ErrorNote error={error} onRetry={reload} />

  const cats = ['All', ...Array.from(new Set(profile.skills.map(s => s.category))).sort()]
  const list = profile.skills.filter(s => (cat === 'All' || s.category === cat) && s.name.toLowerCase().includes(q.toLowerCase()))
  const byCat = Object.entries(profile.skills.reduce<Record<string, number>>((a, s) => { a[s.category] = (a[s.category] || 0) + 1; return a }, {})).map(([label, value]) => ({ label, value })).sort((a, b) => b.value - a.value).slice(0, 6)
  const meta = profile.parse_meta
  const add = async () => {
    setAddErr(null); taskStart('add_skill')
    try { setData(await api.addSkill(newName, newLevel)); taskEnd('add_skill', true); setAddOpen(false); setNewName(''); toast.push('success', 'Skill added. Take an assessment to verify it.') }
    catch (e) { taskEnd('add_skill', false); setAddErr(e instanceof ApiError ? e.message : 'Could not add skill') }
  }

  return (
    <div>
      <PageHeader title="Resume & Skills" subtitle="Every skill below is backed by the exact text it was found in. Correct anything that looks wrong."
        actions={<button className="btn-secondary" onClick={() => setAddOpen(true)}><Plus className="h-4 w-4" aria-hidden />Add a skill</button>} />

      {!profile.has_resume ? (
        <UploadZone onDone={setData} />
      ) : (
        <div className="grid xl:grid-cols-3 gap-6">
          <div className="xl:col-span-2 space-y-6">
            <Card pad={false}>
              <div className="p-5 pb-3 flex flex-wrap items-center justify-between gap-3">
                <CardTitle>{profile.skills.length} skills detected</CardTitle>
                <div className="relative"><Search className="h-4 w-4 absolute left-3 top-3 text-slate-500" aria-hidden /><input className="input !pl-9 w-56" placeholder="Search skills" aria-label="Search skills" value={q} onChange={e => setQ(e.target.value)} /></div>
              </div>
              <div className="px-5 pb-3 flex flex-wrap gap-1.5">{cats.map(c => <button key={c} onClick={() => setCat(c)} aria-pressed={cat === c} className={cx('rounded-full border px-3 min-h-[30px] text-xs font-semibold', cat === c ? 'bg-brand-600 border-brand-600 text-white' : 'border-slate-300 text-slate-700 hover:bg-slate-50')}>{c}</button>)}</div>
              {list.length ? <ul className="border-t border-slate-200">{list.map(s => <SkillRow key={s.name} skill={s} onRemove={async () => { setData(await api.removeSkill(s.name)); toast.push('info', `${s.name} removed`) }} />)}</ul>
                : <Empty title={profile.skills.length ? 'No skills match your filter' : 'No technical skills were detected'} body={profile.skills.length ? undefined : 'This can happen with design-heavy or scanned resumes. Add your skills manually and verify them in the Academy.'} action={!profile.skills.length ? <button className="btn-primary" onClick={() => setAddOpen(true)}>Add a skill</button> : undefined} />}
            </Card>

            <div className="grid md:grid-cols-2 gap-6">
              <Card><CardTitle icon={<Briefcase className="h-4 w-4 text-brand-600" aria-hidden />}>Experience</CardTitle>
                {profile.experience.length ? <ul className="space-y-4">{profile.experience.map((e, i) => <li key={i}><p className="font-bold text-slate-900">{e.role}</p><p className="text-sm text-slate-600">{[e.company, e.duration].filter(Boolean).join(' · ')}</p>{e.description && <p className="text-sm text-slate-700 mt-1 line-clamp-3">{e.description}</p>}</li>)}</ul> : <p className="text-sm text-slate-600">No work experience section was found.</p>}
              </Card>
              <Card><CardTitle icon={<School className="h-4 w-4 text-brand-600" aria-hidden />}>Education</CardTitle>
                {profile.education.length ? <ul className="space-y-4">{profile.education.map((e, i) => <li key={i}><p className="font-bold text-slate-900">{e.degree || e.institution}</p><p className="text-sm text-slate-600">{[e.degree ? e.institution : '', e.year].filter(Boolean).join(' · ')}</p></li>)}</ul> : <p className="text-sm text-slate-600">No education section was found.</p>}
              </Card>
              <Card><CardTitle icon={<GitBranch className="h-4 w-4 text-brand-600" aria-hidden />}>Projects</CardTitle>
                {profile.projects.length ? <ul className="space-y-4">{profile.projects.map((p, i) => <li key={i}><p className="font-bold text-slate-900">{p.name}</p><p className="text-sm text-slate-700 line-clamp-3">{p.description}</p><div className="flex flex-wrap gap-1 mt-1.5">{(p.skills || []).map((s: string) => <Badge key={s} tone="brand">{s}</Badge>)}</div></li>)}</ul> : <p className="text-sm text-slate-600">No projects section was found. Projects are the strongest form of resume evidence.</p>}
              </Card>
              <Card><CardTitle icon={<Award className="h-4 w-4 text-brand-600" aria-hidden />}>Certifications</CardTitle>
                {profile.certifications.length ? <ul className="space-y-2">{profile.certifications.map((c, i) => <li key={i} className="text-sm text-slate-800">{c.name}</li>)}</ul> : <p className="text-sm text-slate-600">No certifications found.</p>}
              </Card>
            </div>
          </div>

          <div className="space-y-6">
            <Card>
              <CardTitle icon={<FileText className="h-4 w-4 text-brand-600" aria-hidden />}>How your resume was read</CardTitle>
              <dl className="text-sm space-y-2">
                <div className="flex justify-between"><dt className="text-slate-600">Method</dt><dd className="font-semibold text-slate-900">{meta.method === 'ocr' ? 'OCR scan' : meta.method === 'docx-text' ? 'Word document' : meta.method === 'pdf-text' ? 'PDF text layer' : meta.method || 'Text'}</dd></div>
                {meta.ocr_confidence != null && <div className="flex justify-between"><dt className="text-slate-600">OCR confidence</dt><dd className="font-semibold text-slate-900">{pct(meta.ocr_confidence)}</dd></div>}
                <div className="flex justify-between"><dt className="text-slate-600">Pages</dt><dd className="font-semibold text-slate-900">{meta.pages ?? 1}</dd></div>
                <div className="flex justify-between"><dt className="text-slate-600">Experience found</dt><dd className="font-semibold text-slate-900">{profile.total_experience_years ? `${profile.total_experience_years} yrs` : 'Not stated'}</dd></div>
              </dl>
              {meta.method === 'ocr' && (meta.ocr_confidence ?? 1) < 0.7 && <p className="text-xs text-amber-900 bg-amber-50 border border-amber-200 rounded-lg p-2.5 mt-3"><ScanText className="h-3.5 w-3.5 inline mr-1" aria-hidden />OCR confidence is low, so some skills may be missed. A text-based PDF or DOCX gives better results.</p>}
              <div className="mt-4"><UploadZone onDone={setData} compact /></div>
            </Card>
            {byCat.length > 1 && <Card><CardTitle>Where your skills sit</CardTitle><BarRows rows={byCat} /></Card>}
          </div>
        </div>
      )}

      <Modal open={addOpen} onClose={() => setAddOpen(false)} title="Add a skill">
        <div className="space-y-4">
          <Field label="Skill name" htmlFor="sk-name" hint="For example Python, React, SQL or Docker."><input id="sk-name" className="input" value={newName} onChange={e => setNewName(e.target.value)} /></Field>
          <Field label="Your current level" htmlFor="sk-level"><select id="sk-level" className="input" value={newLevel} onChange={e => setNewLevel(e.target.value)}><option value="beginner">Beginner</option><option value="intermediate">Intermediate</option><option value="advanced">Advanced</option></select></Field>
          <p className="text-xs text-slate-600">Self-declared skills start with low confidence until you pass an Academy assessment.</p>
          <ErrorNote error={addErr} />
          <div className="flex justify-end gap-2"><button className="btn-ghost" onClick={() => setAddOpen(false)}>Cancel</button><button className="btn-primary" onClick={add} disabled={!newName.trim()}>Add skill</button></div>
        </div>
      </Modal>
    </div>
  )
}
