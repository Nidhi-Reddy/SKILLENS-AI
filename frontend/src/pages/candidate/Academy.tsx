import React, { useCallback, useEffect, useRef, useState } from 'react'
import { BookOpen, Clock, Crown, ExternalLink, Flame, Lock, Play, RotateCcw, ShieldCheck, Star, Trophy, ChevronLeft } from 'lucide-react'
import { api, AcademyOverview, AcademySkill, ApiError, Challenge, ChallengeResult } from '../../lib/api'
import { Route } from '../../lib/router'
import { taskEnd, taskStart } from '../../lib/telemetry'
import { Badge, Bar, Card, CardTitle, Empty, ErrorNote, PageHeader, Ring, Skeleton, Spinner, StatusPill, useAsync, useToast, cx, pct } from '../../components/ui'

function Runner({ ch, onFinish, onExit }: { ch: Challenge; onFinish: (r: ChallengeResult) => void; onExit: () => void }) {
  const [i, setI] = useState(0); const [answers, setAnswers] = useState<Record<string, string>>({}); const [busy, setBusy] = useState(false); const [err, setErr] = useState<string | null>(null)
  const [elapsed, setElapsed] = useState(0); const t0 = useRef(Date.now()); const done = useRef(false)
  const q = ch.questions[i]
  const left = ch.time_limit_seconds ? Math.max(0, ch.time_limit_seconds - elapsed) : null

  const submit = useCallback(async () => {
    if (done.current) return; done.current = true; setBusy(true); setErr(null)
    try { const r = await api.submitChallenge(ch.skill, ch.level, answers, Math.round((Date.now() - t0.current) / 1000)); taskEnd('complete_assessment', true); onFinish(r) }
    catch (e) { done.current = false; setErr(e instanceof ApiError ? e.message : 'Could not submit'); setBusy(false) }
  }, [answers, ch, onFinish])

  useEffect(() => { const id = setInterval(() => setElapsed(Math.floor((Date.now() - t0.current) / 1000)), 500); return () => clearInterval(id) }, [])
  useEffect(() => { if (left === 0) void submit() }, [left, submit])

  const fmt = (s: number) => `${Math.floor(s / 60)}:${String(s % 60).padStart(2, '0')}`
  return (
    <div className="max-w-3xl mx-auto">
      <div className="flex items-center justify-between mb-4">
        <button className="btn-ghost btn-sm" onClick={() => { taskEnd('complete_assessment', false); onExit() }}><ChevronLeft className="h-4 w-4" aria-hidden />Leave</button>
        <div className="flex items-center gap-3 text-sm font-semibold">
          <Badge tone={ch.boss ? 'rose' : 'brand'}>{ch.boss && <Crown className="h-3 w-3" aria-hidden />}{ch.skill} · {ch.name}</Badge>
          <span className={cx('inline-flex items-center gap-1 tabular-nums', left !== null && left < 30 ? 'text-rose-700' : 'text-slate-700')} aria-live="off"><Clock className="h-4 w-4" aria-hidden />{left !== null ? fmt(left) : fmt(elapsed)}</span>
        </div>
      </div>
      <Bar value={((i + (answers[q.id] ? 1 : 0)) / ch.questions.length) * 100} className="mb-5" />
      <Card>
        <p className="text-xs font-semibold text-slate-600 mb-2">Question {i + 1} of {ch.questions.length}</p>
        <h2 className="text-lg font-bold text-slate-900 leading-snug">{q.question}</h2>
        {q.code && <pre className="mt-4 rounded-lg bg-ink-900 text-slate-100 text-sm font-mono p-4 overflow-x-auto"><code>{q.code}</code></pre>}
        <fieldset className="mt-5 space-y-2.5"><legend className="sr-only">Choose one answer</legend>
          {q.options.map(o => (
            <label key={o} className={cx('flex items-start gap-3 rounded-lg border p-3.5 cursor-pointer transition-colors', answers[q.id] === o ? 'border-brand-600 bg-brand-50 ring-1 ring-brand-600' : 'border-slate-300 hover:bg-slate-50')}>
              <input type="radio" name={q.id} className="mt-1 accent-brand-600" checked={answers[q.id] === o} onChange={() => setAnswers({ ...answers, [q.id]: o })} />
              <span className="text-sm text-slate-900">{o}</span>
            </label>
          ))}
        </fieldset>
        <ErrorNote error={err} />
        <div className="flex justify-between mt-6">
          <button className="btn-secondary" disabled={i === 0} onClick={() => setI(i - 1)}>Previous</button>
          {i < ch.questions.length - 1 ? <button className="btn-primary" onClick={() => setI(i + 1)}>Next</button>
            : <button className="btn-primary" disabled={busy} onClick={() => void submit()}>{busy ? <Spinner className="h-4 w-4 !text-white" /> : 'Submit answers'}</button>}
        </div>
        {Object.keys(answers).length < ch.questions.length && i === ch.questions.length - 1 && <p className="text-xs text-amber-800 mt-3">{ch.questions.length - Object.keys(answers).length} question(s) unanswered. They will count as incorrect.</p>}
      </Card>
    </div>
  )
}

function Result({ r, onBack, onNext, nextAvailable }: { r: ChallengeResult; onBack: () => void; onNext: () => void; nextAvailable: boolean }) {
  return (
    <div className="max-w-3xl mx-auto space-y-5">
      <Card>
        <div className="flex items-center gap-6 flex-wrap">
          <Ring value={r.score * 100} size={120} tone={r.passed ? 'green' : 'amber'} sub={`${r.correct}/${r.total} correct`} />
          <div className="flex-1 min-w-[220px]">
            <h2 className="text-xl font-extrabold text-slate-900">{r.passed ? 'Level cleared' : 'Not quite yet'}</h2>
            <p className="text-sm text-slate-700 mt-1">{r.passed ? `You passed ${r.skill} ${r.level_name}. This is now verified evidence on your profile.` : 'You need 70% to pass. Review the explanations below, then try again.'}</p>
            <div className="flex flex-wrap gap-2 mt-3"><Badge tone="brand"><Star className="h-3 w-3" aria-hidden />+{r.xp_earned} XP</Badge><Badge>Total {r.total_xp} XP</Badge><Badge tone="neutral">Player level {r.player_level}</Badge></div>
          </div>
        </div>
        <div className="grid sm:grid-cols-3 gap-3 mt-5 pt-5 border-t border-slate-100 text-sm">
          <div><p className="text-xs font-semibold text-slate-600">Skill level</p><p className="font-bold text-slate-900">{pct(r.state.before.proficiency)} → {pct(r.state.after.proficiency)}</p></div>
          <div><p className="text-xs font-semibold text-slate-600">Uncertainty</p><p className="font-bold text-slate-900">{pct(r.state.before.uncertainty)} → {pct(r.state.after.uncertainty)}</p></div>
          <div><p className="text-xs font-semibold text-slate-600">Evidence status</p><StatusPill status={r.state.after.status} /></div>
        </div>
        <div className="flex flex-wrap gap-2 mt-5">
          <button className="btn-secondary" onClick={onBack}>Back to levels</button>
          {r.passed && nextAvailable ? <button className="btn-primary" onClick={onNext}>Next level<Play className="h-4 w-4" aria-hidden /></button> : !r.passed && <button className="btn-primary" onClick={onNext}><RotateCcw className="h-4 w-4" aria-hidden />Retry level</button>}
        </div>
      </Card>
      <Card><CardTitle>Review</CardTitle>
        <ol className="space-y-5">{r.results.map((x, n) => (
          <li key={x.id} className={cx('rounded-lg border p-4', x.correct ? 'border-emerald-200 bg-emerald-50/50' : 'border-rose-200 bg-rose-50/50')}>
            <p className="text-sm font-bold text-slate-900">{n + 1}. {x.question}</p>
            {x.code && <pre className="mt-2 rounded-md bg-ink-900 text-slate-100 text-xs font-mono p-3 overflow-x-auto"><code>{x.code}</code></pre>}
            <p className="text-sm mt-2"><span className="font-semibold">{x.correct ? 'Correct: ' : 'Your answer: '}</span>{x.chosen ?? 'No answer'}</p>
            {!x.correct && <p className="text-sm"><span className="font-semibold text-emerald-800">Right answer: </span>{x.correct_answer}</p>}
            <p className="text-sm text-slate-700 mt-1.5">{x.explanation}</p>
          </li>))}
        </ol>
        {!r.passed && r.resources.length > 0 && <div className="mt-5 flex flex-wrap gap-2">{r.resources.map(x => <a key={x.url} className="btn-secondary btn-sm" href={x.url} target="_blank" rel="noopener noreferrer"><BookOpen className="h-3.5 w-3.5" aria-hidden />{x.title}</a>)}</div>}
      </Card>
    </div>
  )
}

export default function Academy({ route }: { route: Route }) {
  const ov = useAsync<AcademyOverview>(() => api.academyOverview(), [])
  const sel = route.query.get('skill') || ''
  const [detail, setDetail] = useState<AcademySkill | null>(null); const [dErr, setDErr] = useState<string | null>(null)
  const [challenge, setChallenge] = useState<Challenge | null>(null); const [result, setResult] = useState<ChallengeResult | null>(null); const [starting, setStarting] = useState<number | null>(null)
  const toast = useToast()
  const skills = ov.data?.skills || []

  useEffect(() => { if (!sel && skills.length) route.setQuery('skill', skills[0].name) }, [sel, skills, route])
  const loadDetail = useCallback(() => { if (!sel) return; setDErr(null); api.academySkill(sel).then(setDetail).catch(e => setDErr(e.message)) }, [sel])
  useEffect(() => { setDetail(null); loadDetail() }, [loadDetail])

  const start = async (level: number) => {
    setStarting(level); setResult(null); taskStart('complete_assessment')
    try { setChallenge(await api.startChallenge(sel, level)) } catch (e) { taskEnd('complete_assessment', false); toast.push('error', e instanceof ApiError ? e.message : 'Could not start') } finally { setStarting(null) }
  }
  const finish = useCallback((r: ChallengeResult) => { setChallenge(null); setResult(r); ov.reload(); loadDetail() }, [ov, loadDetail])

  if (ov.loading) return <div className="space-y-4"><Skeleton className="h-10 w-60" /><Skeleton className="h-20" /><Skeleton className="h-72" /></div>
  if (ov.error || !ov.data) return <ErrorNote error={ov.error} onRetry={ov.reload} />
  const o = ov.data

  if (challenge) return <Runner ch={challenge} onFinish={finish} onExit={() => setChallenge(null)} />
  if (result) return <Result r={result} onBack={() => setResult(null)} nextAvailable={!!detail && result.level < detail.levels.length} onNext={() => { const lv = result.passed ? result.level + 1 : result.level; setResult(null); void start(lv) }} />

  return (
    <div>
      <PageHeader title="Skill Academy" subtitle="Pick any skill from your resume, climb its levels, and turn claims into verified evidence. Each level you pass raises your proven skill level." />
      <div className="grid md:grid-cols-[1fr_auto] gap-4 mb-5">
        <Card className="flex items-center gap-5 flex-wrap !py-4">
          <div className="h-14 w-14 rounded-xl bg-amber-50 text-amber-700 flex items-center justify-center text-2xl font-extrabold" aria-label={`Player level ${o.player_level}`}>{o.player_level}</div>
          <div className="flex-1 min-w-[200px]"><div className="flex justify-between text-sm font-bold text-slate-900"><span>{o.xp} XP</span><span className="text-slate-600 font-semibold">{o.xp_per_level - o.xp_into_level} XP to level {o.player_level + 1}</span></div><Bar value={(o.xp_into_level / o.xp_per_level) * 100} tone="amber" className="mt-1.5" /></div>
          <div className="flex items-center gap-1.5 text-sm font-semibold text-slate-800"><Flame className="h-5 w-5 text-orange-500" aria-hidden />{o.streak_days} day streak</div>
        </Card>
        <Card className="flex items-center gap-2 flex-wrap !py-4 max-w-md">{o.badges.map(b => <Badge key={b.id} tone={b.earned ? 'green' : 'neutral'}><span title={b.description}>{b.earned ? <Trophy className="h-3 w-3" aria-hidden /> : <Lock className="h-3 w-3" aria-hidden />}{b.name}</span></Badge>)}</Card>
      </div>

      {!skills.length ? <Card><Empty title="No skills to practise yet" body="Upload a resume or add skills manually, then come back to start leveling up." action={<a className="btn-primary" href="#/c/resume">Go to Resume & Skills</a>} /></Card> : (
        <>
          <div className="mb-5">
            <p className="text-sm font-semibold text-slate-700 mb-2">Skills from your resume</p>
            <div className="flex gap-2.5 overflow-x-auto pb-2 scroll-thin" role="tablist" aria-label="Skills">
              {skills.map(s => (
                <button key={s.name} role="tab" aria-selected={sel === s.name} onClick={() => route.setQuery('skill', s.name)}
                  className={cx('shrink-0 rounded-xl border px-4 py-2.5 text-left transition-colors min-w-[132px]', sel === s.name ? 'border-brand-600 bg-brand-600 text-white shadow-card' : 'border-slate-300 bg-white hover:bg-slate-50')}>
                  <span className="flex items-center gap-1.5 text-sm font-bold">{s.name}{s.verification_status === 'VERIFIED' && <ShieldCheck className={cx('h-3.5 w-3.5', sel === s.name ? 'text-emerald-300' : 'text-emerald-600')} aria-label="verified" />}</span>
                  <span className="flex gap-1 mt-1.5" aria-label={`${s.levels_cleared} of ${s.total_levels} levels cleared`}>{Array.from({ length: s.total_levels }).map((_, k) => <span key={k} className={cx('h-1.5 flex-1 rounded-full', k < s.levels_cleared ? (sel === s.name ? 'bg-emerald-300' : 'bg-emerald-500') : (sel === s.name ? 'bg-white/30' : 'bg-slate-200'))} />)}</span>
                </button>
              ))}
            </div>
          </div>
          <ErrorNote error={dErr} />
          {!detail ? <Skeleton className="h-64" /> : (
            <div className="grid xl:grid-cols-3 gap-6">
              <Card className="xl:col-span-2">
                <CardTitle right={<Badge tone="brand">{detail.category}</Badge>}>{detail.skill}: level path</CardTitle>
                {detail.note && <p className="text-sm text-amber-900 bg-amber-50 border border-amber-200 rounded-lg px-3 py-2 mb-4">{detail.note}</p>}
                <ol className="space-y-3">
                  {detail.levels.map(l => (
                    <li key={l.level} className={cx('flex items-center gap-4 rounded-xl border p-4', l.passed ? 'border-emerald-200 bg-emerald-50/60' : l.unlocked ? 'border-brand-200 bg-white' : 'border-slate-200 bg-slate-50 opacity-80')}>
                      <div className={cx('h-12 w-12 rounded-full flex items-center justify-center shrink-0 font-extrabold', l.passed ? 'bg-emerald-600 text-white' : l.unlocked ? 'bg-brand-600 text-white' : 'bg-slate-200 text-slate-600')}>
                        {l.passed ? <ShieldCheck className="h-6 w-6" aria-label="Passed" /> : !l.unlocked ? <Lock className="h-5 w-5" aria-label="Locked" /> : l.boss ? <Crown className="h-6 w-6" aria-hidden /> : l.level}
                      </div>
                      <div className="flex-1 min-w-0">
                        <p className="font-bold text-slate-900">{l.boss ? 'Boss Round' : `Level ${l.level}`}: {l.name}</p>
                        <p className="text-xs text-slate-600 mt-0.5">{l.question_count} questions · {l.xp_reward} XP{l.time_limit_seconds ? ` · ${Math.round(l.time_limit_seconds / 60)} min limit` : ''}{l.attempts ? ` · best ${pct(l.best_score)}` : ''}</p>
                      </div>
                      <button className={l.passed ? 'btn-secondary btn-sm' : 'btn-primary btn-sm'} disabled={!l.unlocked || starting !== null} onClick={() => void start(l.level)}>
                        {starting === l.level ? <Spinner className="h-4 w-4" /> : l.passed ? 'Replay' : l.unlocked ? <>Start<Play className="h-3.5 w-3.5" aria-hidden /></> : 'Locked'}
                      </button>
                    </li>
                  ))}
                </ol>
                <p className="text-xs text-slate-600 mt-4">Pass mark is {Math.round(detail.pass_mark * 100)}%. Level 2 and above mark the skill as verified evidence for recruiters.</p>
              </Card>
              <div className="space-y-6">
                <Card><CardTitle icon={<BookOpen className="h-4 w-4 text-brand-600" aria-hidden />}>Learn this skill</CardTitle>
                  <ul className="space-y-2">{detail.resources.map(r => <li key={r.url}><a className="flex items-center justify-between gap-2 rounded-lg border border-slate-200 px-3 py-2.5 text-sm font-semibold text-slate-800 hover:bg-slate-50" href={r.url} target="_blank" rel="noopener noreferrer"><span>{r.title}</span><ExternalLink className="h-3.5 w-3.5 text-slate-500 shrink-0" aria-hidden /></a></li>)}</ul>
                  <p className="text-xs text-slate-600 mt-3">Opens in a new tab.</p>
                </Card>
                <Card><CardTitle>Recent attempts</CardTitle>
                  {o.recent.length ? <ul className="space-y-2.5">{o.recent.slice(0, 5).map((a, k) => <li key={k} className="flex items-center justify-between text-sm"><span className="text-slate-800">{a.skill} · L{a.level}</span><span className="flex items-center gap-2"><span className="font-semibold tabular-nums">{pct(a.score)}</span><Badge tone={a.passed ? 'green' : 'amber'}>{a.passed ? 'Passed' : 'Retry'}</Badge></span></li>)}</ul> : <p className="text-sm text-slate-600">No attempts yet. Start Level 1 to earn your first XP.</p>}
                </Card>
              </div>
            </div>
          )}
        </>
      )}
    </div>
  )
}
