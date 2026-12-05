import React, { useState } from 'react'
import { Eye, EyeOff, Activity } from 'lucide-react'
import { api, Session } from '../../lib/api'
import { setTelemetryEnabled, telemetryEnabled } from '../../lib/telemetry'
import { Card, CardTitle, ErrorNote, Field, PageHeader, Skeleton, useAsync, useToast } from '../../components/ui'

export default function ProfileSettings({ session }: { session: Session }) {
  const { data, error, loading, reload, setData } = useAsync(() => api.profile(), [])
  const [headline, setHeadline] = useState<string | null>(null); const [tele, setTele] = useState(telemetryEnabled()); const toast = useToast()
  if (loading) return <Skeleton className="h-64" />
  if (error || !data) return <ErrorNote error={error} onRetry={reload} />
  const toggle = async () => { setData(await api.updateSettings({ is_discoverable: !data.is_discoverable })); toast.push('success', data.is_discoverable ? 'Recruiters can no longer find you in Talent Search.' : 'Recruiters can now find your profile.') }
  const saveHeadline = async () => { setData(await api.updateSettings({ headline: headline ?? data.headline ?? '' })); toast.push('success', 'Headline saved') }
  return (
    <div className="max-w-3xl">
      <PageHeader title="Profile & Privacy" subtitle="You decide who can find your evidence." />
      <Card className="mb-6"><CardTitle>Account</CardTitle>
        <dl className="grid sm:grid-cols-2 gap-4 text-sm"><div><dt className="text-slate-600">Name</dt><dd className="font-semibold text-slate-900">{session.name}</dd></div><div><dt className="text-slate-600">Email</dt><dd className="font-semibold text-slate-900">{session.email}</dd></div></dl>
        <div className="mt-5 flex items-end gap-3"><div className="flex-1"><Field label="Professional headline" htmlFor="hl" hint="Shown to recruiters, for example Machine Learning Engineer."><input id="hl" className="input" value={headline ?? data.headline ?? ''} onChange={e => setHeadline(e.target.value)} maxLength={120} /></Field></div><button className="btn-primary mb-[22px]" onClick={saveHeadline}>Save</button></div>
      </Card>
      <Card className="mb-6">
        <CardTitle icon={data.is_discoverable ? <Eye className="h-4 w-4 text-emerald-600" aria-hidden /> : <EyeOff className="h-4 w-4 text-slate-500" aria-hidden />}>Recruiter visibility</CardTitle>
        <div className="flex items-start justify-between gap-6"><p className="text-sm text-slate-700">{data.is_discoverable ? 'Recruiters can find your resume, skills and verified evidence in Talent Search. Your contact details are visible only on your profile page.' : 'You are hidden from Talent Search. Recruiters only see you if you apply to one of their jobs.'}</p>
          <button role="switch" aria-checked={data.is_discoverable} onClick={toggle} className={`relative h-7 w-12 rounded-full shrink-0 transition-colors ${data.is_discoverable ? 'bg-emerald-600' : 'bg-slate-300'}`}><span className="sr-only">Discoverable by recruiters</span><span className={`absolute top-0.5 h-6 w-6 rounded-full bg-white shadow transition-all ${data.is_discoverable ? 'left-[22px]' : 'left-0.5'}`} /></button></div>
      </Card>
      <Card><CardTitle icon={<Activity className="h-4 w-4 text-brand-600" aria-hidden />}>Usability research</CardTitle>
        <div className="flex items-start justify-between gap-6"><p className="text-sm text-slate-700">SkillLens measures its own usability for the Quality Lab: page views, time on task and error counts. It never records what you type or the content of your resume.</p>
          <button role="switch" aria-checked={tele} onClick={() => { setTelemetryEnabled(!tele); setTele(!tele) }} className={`relative h-7 w-12 rounded-full shrink-0 transition-colors ${tele ? 'bg-brand-600' : 'bg-slate-300'}`}><span className="sr-only">Share anonymous usage metrics</span><span className={`absolute top-0.5 h-6 w-6 rounded-full bg-white shadow transition-all ${tele ? 'left-[22px]' : 'left-0.5'}`} /></button></div>
      </Card>
    </div>
  )
}
