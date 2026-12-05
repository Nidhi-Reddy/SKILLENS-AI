import React, { useEffect, useState } from 'react'
import { MessagesSquare, Send } from 'lucide-react'
import { api, ApiError } from '../../lib/api'
import { Route } from '../../lib/router'
import { Badge, Card, CardTitle, Empty, ErrorNote, PageHeader, Skeleton, Spinner, StatusPill, useAsync, cx, pct } from '../../components/ui'

interface Turn { question: string; skill: string; answer?: string; log?: any }

export default function Interview({ route }: { route: Route }) {
  const base = useAsync(async () => { const [p, jobs] = await Promise.all([api.profile(), api.recommendedJobs()]); return { p, jobs } }, [])
  const [jobId, setJobId] = useState(route.query.get('job') || '')
  const [turns, setTurns] = useState<Turn[]>([]); const [answer, setAnswer] = useState(''); const [busy, setBusy] = useState(false); const [err, setErr] = useState<string | null>(null)
  const [state, setState] = useState<'idle' | 'active' | 'done'>('idle'); const [doneMsg, setDoneMsg] = useState('')
  useEffect(() => { if (!jobId && base.data?.jobs.length) setJobId(base.data.jobs[0].job_id) }, [base.data, jobId])

  if (base.loading) return <Skeleton className="h-72" />
  if (base.error || !base.data) return <ErrorNote error={base.error} onRetry={base.reload} />
  const { p, jobs } = base.data
  if (!p.skills.length) return <><PageHeader title="Practice Interview" /><Card><Empty title="Upload a resume first" body="Interview questions target the skills where your evidence is weakest for the job you choose." action={<a className="btn-primary" href="#/c/resume">Upload resume</a>} /></Card></>

  const step = async (userAnswer?: string) => {
    setBusy(true); setErr(null)
    const last = turns[turns.length - 1]
    try {
      const r = await api.interviewStep({ candidate_id: p.id, job_id: jobId, user_answer: userAnswer, last_question_text: last?.question, last_target_skill: last?.skill, questions_asked: turns.filter(t => t.answer).length })
      setTurns(prev => { const copy = [...prev]; if (userAnswer && copy.length) copy[copy.length - 1] = { ...copy[copy.length - 1], answer: userAnswer, log: r.update_log }; return copy })
      if (r.status === 'ACTIVE' && r.current_question) { setTurns(prev => [...prev, { question: r.current_question.question_text, skill: r.current_question.target_skill }]); setState('active') }
      else { setState('done'); setDoneMsg(r.message || 'Interview complete.') }
      setAnswer('')
    } catch (e) { setErr(e instanceof ApiError ? e.message : 'Interview step failed') } finally { setBusy(false) }
  }
  const words = answer.trim().split(/\s+/).filter(Boolean).length

  return (
    <div>
      <PageHeader title="Practice Interview" subtitle="Questions are chosen where your evidence is least certain for the target job. Strong answers raise your verified level; weak ones are flagged so you know what to study." />
      <div className="grid xl:grid-cols-3 gap-6">
        <div className="xl:col-span-2 space-y-4">
          {state === 'idle' ? (
            <Card className="text-center !py-12"><MessagesSquare className="h-10 w-10 text-brand-600 mx-auto" aria-hidden /><h2 className="text-lg font-bold text-slate-900 mt-3">Ready when you are</h2><p className="text-sm text-slate-600 mt-1 max-w-md mx-auto">You will get up to five questions. Answer in a few sentences, the way you would in a real interview.</p>
              <div className="max-w-sm mx-auto mt-6 text-left"><label className="label" htmlFor="ij">Target job</label><select id="ij" className="input" value={jobId} onChange={e => setJobId(e.target.value)}>{jobs.map(j => <option key={j.job_id} value={j.job_id}>{j.title} · {j.company}</option>)}</select></div>
              <button className="btn-primary mt-5" disabled={busy || !jobId} onClick={() => void step()}>{busy ? <Spinner className="h-4 w-4 !text-white" /> : 'Start interview'}</button><div className="mt-3"><ErrorNote error={err} /></div></Card>
          ) : (
            <>
              {turns.map((t, i) => (
                <div key={i} className="space-y-3">
                  <div className="flex gap-3"><div className="h-9 w-9 rounded-full bg-brand-600 text-white flex items-center justify-center shrink-0"><MessagesSquare className="h-4 w-4" aria-hidden /></div><div className="card p-4 flex-1"><Badge tone="brand">{t.skill}</Badge><p className="text-sm text-slate-900 mt-2 leading-relaxed">{t.question}</p></div></div>
                  {t.answer && <div className="flex gap-3 justify-end"><div className="rounded-xl bg-slate-900 text-white p-4 max-w-[85%] text-sm leading-relaxed">{t.answer}</div></div>}
                  {t.log && <div className={cx('ml-12 rounded-lg border p-3 text-sm', t.log.conflict_detected ? 'border-rose-200 bg-rose-50' : 'border-emerald-200 bg-emerald-50')}><p className="font-semibold text-slate-900 mb-1">Feedback on {t.skill}</p><p className="text-slate-800">Skill level {pct(t.log.before_proficiency)} → {pct(t.log.after_proficiency)} · Uncertainty {pct(t.log.before_uncertainty)} → {pct(t.log.after_uncertainty)} <span className="ml-1"><StatusPill status={t.log.verification_status} /></span></p>{t.log.conflict_reason && <p className="text-rose-900 mt-1">{t.log.conflict_reason}</p>}</div>}
                </div>
              ))}
              {state === 'active' && !turns[turns.length - 1]?.answer && (
                <Card>
                  <label className="label" htmlFor="ans">Your answer</label>
                  <textarea id="ans" className="input !py-2 min-h-[140px]" value={answer} onChange={e => setAnswer(e.target.value)} placeholder="Explain the concepts, trade-offs and a concrete example from your work." />
                  <div className="flex items-center justify-between mt-3"><span className={cx('text-xs', words < 20 ? 'text-amber-800' : 'text-slate-600')}>{words} words{words < 20 ? ' · aim for at least 20' : ''}</span><button className="btn-primary" disabled={busy || words < 3} onClick={() => void step(answer)}>{busy ? <Spinner className="h-4 w-4 !text-white" /> : <>Submit answer<Send className="h-4 w-4" aria-hidden /></>}</button></div>
                  <div className="mt-2"><ErrorNote error={err} /></div>
                </Card>
              )}
              {state === 'done' && <Card className="border-emerald-200"><p className="font-bold text-slate-900">Interview complete</p><p className="text-sm text-slate-700 mt-1">{doneMsg}</p><div className="flex gap-2 mt-4"><a className="btn-primary" href={`#/c/report?job=${jobId}`}>See updated gap report</a><button className="btn-secondary" onClick={() => { setTurns([]); setState('idle') }}>Practise again</button></div></Card>}
            </>
          )}
        </div>
        <Card><CardTitle>How scoring works</CardTitle>
          <ul className="space-y-3 text-sm text-slate-700"><li>Each question targets the requirement where your evidence is least certain.</li><li>Answers are scored on how many of the question's key concepts they cover and on depth, not on length alone.</li><li>A weak answer on a skill you claim strongly is flagged as a contradiction so it can be fixed before a recruiter sees it.</li><li>Interview practice is evidence of a different kind than Academy levels. Use both.</li></ul></Card>
      </div>
    </div>
  )
}
