import React, { useEffect, useRef, useState } from 'react'
import { FileDown, Search, ShieldCheck, UploadCloud, X, Users } from 'lucide-react'
import { api, ApiError, PoolCandidate } from '../../lib/api'
import { Route } from '../../lib/router'
import { taskEnd, taskStart } from '../../lib/telemetry'
import { Avatar, Badge, Card, Chip, Empty, ErrorNote, PageHeader, Ring, Skeleton, Spinner, useAsync, useToast, cx } from '../../components/ui'

export default function TalentSearch({ route }: { route: Route }) {
  const facets = useAsync(() => api.facets(), [])
  const jobs = useAsync(() => api.myJobs(), [])
  const [q, setQ] = useState(''); const [skills, setSkills] = useState<string[]>([]); const [skillInput, setSkillInput] = useState(''); const [match, setMatch] = useState('all')
  const [minYears, setMinYears] = useState(''); const [verified, setVerified] = useState(false); const [jobId, setJobId] = useState(route.query.get('job') || ''); const [sort, setSort] = useState('relevance')
  const [limit, setLimit] = useState(20); const [res, setRes] = useState<{ total: number; items: PoolCandidate[] } | null>(null); const [busy, setBusy] = useState(false); const [err, setErr] = useState<string | null>(null)
  const [picked, setPicked] = useState<string[]>([]); const file = useRef<HTMLInputElement>(null); const [uploading, setUploading] = useState(false); const toast = useToast()

  useEffect(() => {
    const t = setTimeout(() => {
      setBusy(true); setErr(null); taskStart('search_candidates')
      api.searchCandidates({ q, skills: skills.join(','), match, min_years: minYears ? Number(minYears) : undefined, verified_only: verified, job_id: jobId || undefined, sort: jobId && sort === 'relevance' ? 'relevance' : sort, limit })
        .then(r => { setRes(r); taskEnd('search_candidates', true) }).catch(e => { setErr(e.message); taskEnd('search_candidates', false) }).finally(() => setBusy(false))
    }, 250)
    return () => clearTimeout(t)
  }, [q, skills, match, minYears, verified, jobId, sort, limit])

  const addSkill = (s: string) => { const v = s.trim(); if (v && !skills.some(x => x.toLowerCase() === v.toLowerCase())) setSkills([...skills, v]); setSkillInput('') }
  const togglePick = (id: string) => setPicked(p => p.includes(id) ? p.filter(x => x !== id) : p.length < 4 ? [...p, id] : p)
  const upload = async (f?: File) => {
    if (!f) return; setUploading(true)
    try { const p = await api.upload(f); toast.push('success', `${p.name} added to the pool with ${p.skills_found} skills.`); setLimit(l => l + 0); setQ(x => x + ' '); setQ(x => x.trim()) }
    catch (e) { toast.push('error', e instanceof ApiError ? e.message : 'Upload failed') } finally { setUploading(false); if (file.current) file.current.value = '' }
  }
  const suggestions = (facets.data?.skills || []).filter(s => !skills.includes(s.name) && s.name.toLowerCase().includes(skillInput.toLowerCase())).slice(0, skillInput ? 8 : 14)

  return (
    <div>
      <PageHeader title="Talent Search" subtitle={`Every discoverable resume on the platform${facets.data ? ` (${facets.data.pool_size})` : ''}. Search by skill, experience and verified proof.`}
        actions={<><input ref={file} type="file" className="sr-only" aria-label="Add resume to pool" accept=".pdf,.docx,.png,.jpg,.jpeg,.txt" onChange={e => void upload(e.target.files?.[0])} /><button className="btn-secondary" disabled={uploading} onClick={() => file.current?.click()}>{uploading ? <Spinner className="h-4 w-4" /> : <UploadCloud className="h-4 w-4" aria-hidden />}Add resume to pool</button>
          <a className={cx('btn-primary', picked.length < 2 && 'pointer-events-none opacity-50')} aria-disabled={picked.length < 2} href={`#/r/compare?ids=${picked.join(',')}${jobId ? `&job=${jobId}` : ''}`}>Compare {picked.length ? `(${picked.length})` : ''}</a></>} />
      <div className="grid lg:grid-cols-[300px_1fr] gap-6">
        <aside aria-label="Filters"><Card className="space-y-5 lg:sticky lg:top-6">
          <div><label className="label" htmlFor="tq">Search</label><div className="relative"><Search className="h-4 w-4 absolute left-3 top-3 text-slate-500" aria-hidden /><input id="tq" className="input !pl-9" placeholder="Name, title or keyword" value={q} onChange={e => setQ(e.target.value)} /></div></div>
          <div><label className="label" htmlFor="sk">Skills</label>
            <input id="sk" className="input" placeholder="Type a skill and press Enter" value={skillInput} onChange={e => setSkillInput(e.target.value)} onKeyDown={e => { if (e.key === 'Enter') { e.preventDefault(); addSkill(skillInput) } }} />
            {skills.length > 0 && <div className="flex flex-wrap gap-1.5 mt-2.5">{skills.map(s => <Chip key={s} active onRemove={() => setSkills(skills.filter(x => x !== s))}>{s}</Chip>)}</div>}
            <div className="flex flex-wrap gap-1.5 mt-2.5">{suggestions.map(s => <button key={s.name} onClick={() => addSkill(s.name)} className="rounded-full border border-slate-300 px-2.5 min-h-[28px] text-xs font-medium text-slate-700 hover:bg-slate-50">{s.name} <span className="text-slate-500">{s.count}</span></button>)}</div>
            {skills.length > 1 && <div className="flex gap-4 mt-3 text-sm">{(['all', 'any'] as const).map(m => <label key={m} className="flex items-center gap-1.5"><input type="radio" name="match" className="accent-brand-600" checked={match === m} onChange={() => setMatch(m)} />Match {m}</label>)}</div>}
          </div>
          <div><label className="label" htmlFor="yrs">Minimum years of experience</label><input id="yrs" type="number" min={0} className="input" value={minYears} onChange={e => setMinYears(e.target.value)} /></div>
          <label className="flex items-center gap-2.5 text-sm font-semibold text-slate-800"><input type="checkbox" className="h-4 w-4 accent-brand-600" checked={verified} onChange={e => setVerified(e.target.checked)} />Only candidates with verified skills</label>
          <div><label className="label" htmlFor="jb">Rank against a job</label><select id="jb" className="input" value={jobId} onChange={e => setJobId(e.target.value)}><option value="">None</option>{(jobs.data || []).map(j => <option key={j.id} value={j.id}>{j.title}</option>)}</select></div>
          <div><label className="label" htmlFor="so">Sort by</label><select id="so" className="input" value={sort} onChange={e => setSort(e.target.value)}><option value="relevance">Relevance</option><option value="experience">Experience</option><option value="verified">Verified skills</option><option value="name">Name</option></select></div>
        </Card></aside>

        <div>
          <ErrorNote error={err} />
          {!res ? <div className="space-y-3"><Skeleton className="h-32" /><Skeleton className="h-32" /></div> : (
            <>
              <p className="text-sm text-slate-700 mb-3" aria-live="polite">{busy ? 'Searching…' : `${res.total} candidate${res.total === 1 ? '' : 's'} found`}</p>
              {!res.items.length ? <Card><Empty icon={<Users className="h-6 w-6" aria-hidden />} title="No candidates match these filters" body="Remove a skill or switch to Match any to widen the search." /></Card> : (
                <ul className="space-y-3">
                  {res.items.map(c => (
                    <li key={c.id}><Card className="flex gap-4 items-start">
                      <input type="checkbox" className="mt-4 h-4 w-4 accent-brand-600" aria-label={`Select ${c.name} to compare`} checked={picked.includes(c.id)} onChange={() => togglePick(c.id)} />
                      <Avatar name={c.name} size={44} />
                      <div className="flex-1 min-w-0">
                        <div className="flex items-center gap-2 flex-wrap"><a href={`#/r/candidate/${c.id}${jobId ? `?job=${jobId}` : ''}`} className="font-extrabold text-slate-900 hover:text-brand-700">{c.name}</a>{c.verified_count > 0 && <Badge tone="green"><ShieldCheck className="h-3 w-3" aria-hidden />{c.verified_count} verified</Badge>}</div>
                        <p className="text-sm text-slate-600">{[c.headline, c.years ? `${c.years} yrs experience` : null].filter(Boolean).join(' · ') || 'Early-career'}</p>
                        <div className="flex flex-wrap gap-1.5 mt-2.5">{c.top_skills.map(s => <Badge key={s.name} tone={c.matched_skills.includes(s.name) ? 'brand' : s.verified ? 'green' : 'neutral'}>{s.verified && '✓ '}{s.name}</Badge>)}{c.skill_count > c.top_skills.length && <span className="text-xs text-slate-600 self-center">+{c.skill_count - c.top_skills.length} more</span>}</div>
                      </div>
                      {c.fit_score !== null && <Ring value={c.fit_score} size={64} stroke={7} tone={c.fit_score >= 70 ? 'green' : c.fit_score >= 45 ? 'brand' : 'amber'} label="Fit" />}
                      <div className="flex flex-col gap-2"><a className="btn-primary btn-sm" href={`#/r/candidate/${c.id}${jobId ? `?job=${jobId}` : ''}`}>View evidence</a>{c.has_resume && <button className="btn-secondary btn-sm" onClick={() => api.downloadResume(c.id, c.name).catch(e => toast.push('error', e.message))}><FileDown className="h-3.5 w-3.5" aria-hidden />Resume</button>}</div>
                    </Card></li>
                  ))}
                </ul>
              )}
              {res.total > res.items.length && <div className="text-center mt-5"><button className="btn-secondary" onClick={() => setLimit(limit + 20)}>Show more</button></div>}
            </>
          )}
        </div>
      </div>
    </div>
  )
}
