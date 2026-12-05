import React from 'react'
import { ArrowRight, BadgeCheck, Briefcase, FileUp, Flame, Sparkles, Target, Trophy, UploadCloud } from 'lucide-react'
import { api, Session, ImpactReport } from '../../lib/api'
import { Badge, Bar, Card, CardTitle, Empty, ErrorNote, PageHeader, Ring, Skeleton, Stat, StatusPill, useAsync, cx, fmtDate } from '../../components/ui'

type Step = { label: string; done: boolean; to: string }

export default function CandidateDashboard({ session }: { session: Session }) {
  const { data, error, loading, reload } = useAsync(async () => {
    const [profile, jobs, apps, academy] = await Promise.all([api.profile(), api.recommendedJobs(), api.myApplications(), api.academyOverview()])
    const top = jobs[0]
    let report: ImpactReport | null = null
    if (top && profile.skills.length) { try { report = await api.report(profile.id, top.job_id) } catch { report = null } }
    return { profile, jobs, apps, academy, report }
  }, [])

  if (loading) return <div className="space-y-4"><Skeleton className="h-10 w-72" /><div className="grid sm:grid-cols-4 gap-4"><Skeleton className="h-28" /><Skeleton className="h-28" /><Skeleton className="h-28" /><Skeleton className="h-28" /></div><Skeleton className="h-64" /></div>
  if (error || !data) return <ErrorNote error={error} onRetry={reload} />
  const { profile, jobs, apps, academy, report } = data
  const top = jobs[0]
  const steps: Step[] = [
    { label: 'Upload resume', done: profile.has_resume, to: '/c/resume' },
    { label: 'Review evidence', done: profile.skills.length > 0, to: '/c/resume' },
    { label: 'Check skill gaps', done: !!report, to: '/c/report' },
    { label: 'Pass an assessment', done: profile.verified_count > 0 || academy.skills.some(s => s.levels_cleared > 0), to: '/c/academy' },
    { label: 'Apply to a job', done: apps.length > 0, to: '/c/jobs' },
  ]
  const nextStep = steps.find(s => !s.done)
  const firstName = session.name.split(' ')[0]

  return (
    <div>
      <PageHeader title={`Welcome back, ${firstName}`} subtitle="Your path from resume to offer, with the evidence at every step."
        actions={<a className="btn-primary" href="#/c/resume"><FileUp className="h-4 w-4" aria-hidden />{profile.has_resume ? 'Update resume' : 'Upload resume'}</a>} />

      <Card className="mb-6">
        <CardTitle icon={<Sparkles className="h-4 w-4 text-brand-600" aria-hidden />} right={nextStep && <a className="btn-primary btn-sm" href={`#${nextStep.to}`}>Continue: {nextStep.label}<ArrowRight className="h-3.5 w-3.5" aria-hidden /></a>}>Your hiring pipeline</CardTitle>
        <ol className="grid sm:grid-cols-5 gap-3">
          {steps.map((s, i) => (
            <li key={s.label}>
              <a href={`#${s.to}`} className={cx('block rounded-lg border p-3 h-full transition-colors', s.done ? 'border-emerald-200 bg-emerald-50' : s === nextStep ? 'border-brand-200 bg-brand-50' : 'border-slate-200 hover:bg-slate-50')}>
                <div className="flex items-center gap-2 mb-1.5">
                  <span className={cx('h-6 w-6 rounded-full flex items-center justify-center text-xs font-bold', s.done ? 'bg-emerald-600 text-white' : 'bg-white border border-slate-300 text-slate-700')}>{s.done ? '✓' : i + 1}</span>
                  <span className="text-xs font-semibold text-slate-600">{s.done ? 'Done' : s === nextStep ? 'Next' : 'To do'}</span>
                </div>
                <p className="text-sm font-bold text-slate-900">{s.label}</p>
              </a>
            </li>
          ))}
        </ol>
      </Card>

      <div className="grid sm:grid-cols-2 xl:grid-cols-4 gap-4 mb-6">
        <Stat label="Skills with evidence" value={profile.skills.length} hint={profile.has_resume ? `${profile.total_experience_years || 0} yrs experience found` : 'Upload a resume to begin'} icon={<FileUp className="h-5 w-5" aria-hidden />} />
        <Stat label="Verified skills" value={profile.verified_count} hint="Confirmed by assessments" icon={<BadgeCheck className="h-5 w-5" aria-hidden />} tone="green" />
        <Stat label="Best job match" value={top ? `${Math.round(top.fit_score)}%` : '–'} hint={top ? top.title : 'No active jobs yet'} icon={<Target className="h-5 w-5" aria-hidden />} tone="sky" />
        <Stat label="Applications" value={apps.length} hint={apps.length ? `${apps.filter(a => a.status === 'INTERVIEW').length} at interview stage` : 'None yet'} icon={<Briefcase className="h-5 w-5" aria-hidden />} tone="amber" />
      </div>

      <div className="grid xl:grid-cols-3 gap-6">
        <div className="xl:col-span-2 space-y-6">
          <Card>
            <CardTitle right={top && <a className="text-sm font-semibold text-brand-700 hover:underline" href={`#/c/report?job=${top.job_id}`}>Open full report</a>}>Priority gaps for your best match</CardTitle>
            {!profile.skills.length ? (
              <Empty icon={<UploadCloud className="h-6 w-6" aria-hidden />} title="No evidence yet" body="Upload your resume and SkillLens will show exactly which requirements you meet and which need proof." action={<a className="btn-primary" href="#/c/resume">Upload resume</a>} />
            ) : report && top ? (
              <div>
                <div className="flex items-center gap-5 mb-5">
                  <Ring value={report.fit_score} size={96} stroke={10} tone={report.fit_score >= 70 ? 'green' : report.fit_score >= 45 ? 'brand' : 'amber'} />
                  <div className="min-w-0">
                    <p className="font-bold text-slate-900">{top.title}</p><p className="text-sm text-slate-600">{top.company} · {top.location}</p>
                    <p className="text-sm text-slate-700 mt-1">Rank {report.rank} of {report.pool_size} candidates on the platform</p>
                  </div>
                </div>
                {report.best_next_step && (
                  <div className="rounded-lg bg-brand-50 border border-brand-100 p-4 mb-4">
                    <p className="text-sm font-bold text-brand-900">Best next step: {report.best_next_step.skill}</p>
                    <p className="text-sm text-slate-700 mt-1">{report.best_next_step.action}</p>
                    <p className="text-xs text-slate-600 mt-2">Estimated effect on your match: +{report.best_next_step.fit_delta} points. This is a simulation, not a hiring guarantee.</p>
                  </div>
                )}
                <ul className="divide-y divide-slate-100">
                  {report.requirements.filter(r => r.status !== 'VERIFIED').slice(0, 4).map(r => (
                    <li key={r.skill} className="py-3 flex items-center gap-3 flex-wrap">
                      <span className="font-semibold text-slate-900 w-36 truncate">{r.skill}</span><StatusPill status={r.status} />
                      <span className="text-sm text-slate-600 flex-1 min-w-[180px]">{r.recommended_action}</span>
                      <a className="btn-secondary btn-sm" href={`#/c/academy?skill=${encodeURIComponent(r.skill)}`}>Practice</a>
                    </li>
                  ))}
                </ul>
              </div>
            ) : <Empty title="No job to compare yet" body="Active jobs appear here as soon as recruiters publish them." />}
          </Card>

          <Card pad={false}>
            <div className="p-5 pb-3"><CardTitle right={<a className="text-sm font-semibold text-brand-700 hover:underline" href="#/c/jobs">All jobs</a>}>Recommended jobs</CardTitle></div>
            <ul className="divide-y divide-slate-100">
              {jobs.slice(0, 4).map(j => (
                <li key={j.job_id} className="px-5 py-4 flex items-center gap-4 flex-wrap">
                  <div className="min-w-0 flex-1"><p className="font-bold text-slate-900 truncate">{j.title}</p><p className="text-sm text-slate-600">{j.company} · {j.location}</p></div>
                  <div className="w-36"><div className="flex justify-between text-xs font-semibold text-slate-600 mb-1"><span>Match</span><span>{Math.round(j.fit_score)}%</span></div><Bar value={j.fit_score} tone={j.fit_score >= 70 ? 'green' : 'brand'} /></div>
                  <a className="btn-secondary btn-sm" href={`#/c/report?job=${j.job_id}`}>Gap report</a>
                </li>
              ))}
              {!jobs.length && <li><Empty title="No jobs yet" /></li>}
            </ul>
          </Card>
        </div>

        <div className="space-y-6">
          <Card>
            <CardTitle icon={<Trophy className="h-4 w-4 text-amber-500" aria-hidden />}>Academy</CardTitle>
            <div className="flex items-center gap-4">
              <div className="h-14 w-14 rounded-xl bg-amber-50 text-amber-700 flex items-center justify-center text-xl font-extrabold" aria-label={`Player level ${academy.player_level}`}>{academy.player_level}</div>
              <div className="flex-1"><p className="text-sm font-bold text-slate-900">{academy.xp} XP</p><Bar value={(academy.xp_into_level / academy.xp_per_level) * 100} tone="amber" className="mt-1.5" /><p className="text-xs text-slate-600 mt-1">{academy.xp_per_level - academy.xp_into_level} XP to level {academy.player_level + 1}</p></div>
            </div>
            <div className="flex items-center gap-2 mt-4 text-sm text-slate-700"><Flame className="h-4 w-4 text-orange-500" aria-hidden />{academy.streak_days ? `${academy.streak_days}-day practice streak` : 'Start a practice streak today'}</div>
            <div className="flex flex-wrap gap-1.5 mt-4">{academy.badges.map(b => <Badge key={b.id} tone={b.earned ? 'green' : 'neutral'}><span title={b.description}>{b.earned ? '✓ ' : ''}{b.name}</span></Badge>)}</div>
            <a className="btn-primary w-full mt-4" href="#/c/academy">Continue learning</a>
          </Card>

          <Card>
            <CardTitle>Recent applications</CardTitle>
            {apps.length ? <ul className="space-y-3">{apps.slice(0, 4).map(a => (
              <li key={a.id} className="flex items-start justify-between gap-3"><div className="min-w-0"><p className="text-sm font-bold text-slate-900 truncate">{a.job_title}</p><p className="text-xs text-slate-600">{a.company_name} · {fmtDate(a.applied_at)}</p></div><Badge tone={a.status === 'INTERVIEW' || a.status === 'OFFER' ? 'green' : a.status === 'REJECTED' ? 'rose' : 'brand'}>{a.status.charAt(0) + a.status.slice(1).toLowerCase()}</Badge></li>
            ))}</ul> : <p className="text-sm text-slate-600">You have not applied through SkillLens yet. Track outside applications in the <a className="font-semibold text-brand-700 underline" href="#/c/tracker">Job Tracker</a>.</p>}
          </Card>
        </div>
      </div>
    </div>
  )
}
