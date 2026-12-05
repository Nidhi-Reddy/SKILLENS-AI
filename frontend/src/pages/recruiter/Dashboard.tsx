import React from 'react'
import { Briefcase, FileStack, ShieldCheck, Users, Search, PlusCircle } from 'lucide-react'
import { api, Session } from '../../lib/api'
import { Badge, Card, CardTitle, Empty, ErrorNote, PageHeader, Skeleton, Stat, useAsync, fmtDate } from '../../components/ui'
import { BarRows } from '../../components/charts'

const STAGES = ['APPLIED', 'SHORTLISTED', 'INTERVIEW', 'OFFER', 'REJECTED']

export default function RecruiterDashboard({ session }: { session: Session }) {
  const { data, error, loading, reload } = useAsync(() => api.recOverview(), [])
  if (loading) return <div className="space-y-4"><Skeleton className="h-10 w-72" /><div className="grid sm:grid-cols-4 gap-4"><Skeleton className="h-28" /><Skeleton className="h-28" /><Skeleton className="h-28" /><Skeleton className="h-28" /></div><Skeleton className="h-64" /></div>
  if (error || !data) return <ErrorNote error={error} onRetry={reload} />
  return (
    <div>
      <PageHeader title={`Hello, ${session.name.split(' ')[0]}`} subtitle={`${session.company_name || 'Your hiring workspace'}. Find candidates by evidence, not keywords.`}
        actions={<><a className="btn-secondary" href="#/r/talent"><Search className="h-4 w-4" aria-hidden />Search talent</a><a className="btn-primary" href="#/r/jobs?new=1"><PlusCircle className="h-4 w-4" aria-hidden />Create job</a></>} />
      <div className="grid sm:grid-cols-2 xl:grid-cols-4 gap-4 mb-6">
        <Stat label="Candidates in pool" value={data.pool_size} hint="Discoverable resumes" icon={<Users className="h-5 w-5" aria-hidden />} />
        <Stat label="With verified skills" value={data.candidates_with_verified_skills} hint="Passed Academy assessments" icon={<ShieldCheck className="h-5 w-5" aria-hidden />} tone="green" />
        <Stat label="Active jobs" value={data.active_jobs} icon={<Briefcase className="h-5 w-5" aria-hidden />} tone="sky" />
        <Stat label="Applications" value={data.applications} icon={<FileStack className="h-5 w-5" aria-hidden />} tone="amber" />
      </div>
      <div className="grid xl:grid-cols-3 gap-6">
        <Card className="xl:col-span-2" pad={false}>
          <div className="p-5 pb-3"><CardTitle right={<a href="#/r/pipeline" className="text-sm font-semibold text-brand-700 hover:underline">Open pipeline</a>}>Recent applications</CardTitle></div>
          {data.recent_applications.length ? (
            <ul className="divide-y divide-slate-100">{data.recent_applications.map(a => (
              <li key={a.application_id} className="px-5 py-3.5 flex items-center gap-4 flex-wrap">
                <div className="flex-1 min-w-[200px]"><a className="font-bold text-slate-900 hover:text-brand-700" href={`#/r/candidate/${a.candidate_id}?job=${a.job_id}`}>{a.candidate_name}</a><p className="text-sm text-slate-600">{a.job_title} · {fmtDate(a.applied_at)}</p></div>
                <Badge tone={a.status === 'OFFER' || a.status === 'INTERVIEW' ? 'green' : a.status === 'REJECTED' ? 'rose' : 'brand'}>{a.status.charAt(0) + a.status.slice(1).toLowerCase()}</Badge>
              </li>))}</ul>
          ) : <Empty title="No applications yet" body="When candidates apply to your jobs, they appear here with their evidence summary." action={<a className="btn-primary" href="#/r/jobs">Manage jobs</a>} />}
        </Card>
        <div className="space-y-6">
          <Card><CardTitle>Pipeline</CardTitle><BarRows rows={STAGES.map(s => ({ label: s.charAt(0) + s.slice(1).toLowerCase(), value: data.by_status[s] || 0 }))} max={Math.max(1, ...Object.values(data.by_status))} /></Card>
          <Card><CardTitle right={<a href="#/r/jobs" className="text-sm font-semibold text-brand-700 hover:underline">Manage</a>}>Your jobs</CardTitle>
            {data.jobs.length ? <ul className="space-y-3">{data.jobs.slice(0, 5).map(j => <li key={j.id} className="flex items-center justify-between gap-3"><a className="text-sm font-bold text-slate-900 hover:text-brand-700 truncate" href={`#/r/matching?job=${j.id}`}>{j.title}</a><Badge tone={j.status === 'ACTIVE' ? 'green' : 'neutral'}>{j.applicants} applicants</Badge></li>)}</ul> : <p className="text-sm text-slate-600">You have not created a job yet.</p>}
          </Card>
        </div>
      </div>
    </div>
  )
}
