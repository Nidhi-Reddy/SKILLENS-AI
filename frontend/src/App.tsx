import React, { useCallback, useEffect, useState } from 'react'
import { api, getToken, setToken, setUnauthorizedHandler, Session } from './lib/api'
import { useRoute, navigate } from './lib/router'
import { pageView, setSender, startTelemetry } from './lib/telemetry'
import { observeVitals } from './lib/auditor'
import Shell from './components/Shell'
import { ToastProvider, Spinner, Empty } from './components/ui'
import Auth from './pages/Auth'
import CandidateDashboard from './pages/candidate/Dashboard'
import ResumeSkills from './pages/candidate/ResumeSkills'
import GapReport from './pages/candidate/GapReport'
import Jobs from './pages/candidate/Jobs'
import Tracker from './pages/candidate/Tracker'
import Academy from './pages/candidate/Academy'
import Interview from './pages/candidate/Interview'
import ProfileSettings from './pages/candidate/ProfileSettings'
import RecruiterDashboard from './pages/recruiter/Dashboard'
import TalentSearch from './pages/recruiter/TalentSearch'
import CandidateDetail from './pages/recruiter/CandidateDetail'
import RecruiterJobs from './pages/recruiter/Jobs'
import Matching from './pages/recruiter/Matching'
import Pipeline from './pages/recruiter/Pipeline'
import Compare from './pages/recruiter/Compare'
import QualityLab from './pages/shared/QualityLab'

setSender((sid, ev) => api.sendEvents(sid, ev))
startTelemetry()
observeVitals()

export default function App() {
  const [session, setSession] = useState<Session | null>(null)
  const [booting, setBooting] = useState(!!getToken())
  const route = useRoute()

  const logout = useCallback(() => { setToken(null); setSession(null); navigate('/') }, [])
  useEffect(() => { setUnauthorizedHandler(logout) }, [logout])
  useEffect(() => {
    if (!getToken()) { setBooting(false); return }
    api.me().then(m => setSession({ ...m, access_token: getToken()! })).catch(() => setToken(null)).finally(() => setBooting(false))
  }, [])
  useEffect(() => { pageView(route.path) }, [route.path])

  const onSession = (s: Session) => { setToken(s.access_token); setSession(s); navigate(s.role === 'CANDIDATE' ? '/c' : '/r') }

  if (booting) return <div className="min-h-screen flex items-center justify-center"><Spinner className="h-8 w-8" /></div>
  if (!session) return <ToastProvider><Auth onSession={onSession} /></ToastProvider>

  const isCand = session.role === 'CANDIDATE'
  const p = route.path
  let page: React.ReactNode
  if (p === '/lab') page = <QualityLab session={session} />
  else if (isCand && (p === '/' || p === '/c')) page = <CandidateDashboard session={session} />
  else if (isCand && p === '/c/resume') page = <ResumeSkills />
  else if (isCand && p === '/c/report') page = <GapReport route={route} />
  else if (isCand && p === '/c/jobs') page = <Jobs />
  else if (isCand && p === '/c/tracker') page = <Tracker />
  else if (isCand && p === '/c/academy') page = <Academy route={route} />
  else if (isCand && p === '/c/interview') page = <Interview route={route} />
  else if (isCand && p === '/c/settings') page = <ProfileSettings session={session} />
  else if (!isCand && (p === '/' || p === '/r')) page = <RecruiterDashboard session={session} />
  else if (!isCand && p === '/r/talent') page = <TalentSearch route={route} />
  else if (!isCand && p.startsWith('/r/candidate/')) page = <CandidateDetail id={p.split('/')[3]} route={route} />
  else if (!isCand && p === '/r/jobs') page = <RecruiterJobs />
  else if (!isCand && p === '/r/matching') page = <Matching route={route} />
  else if (!isCand && p === '/r/pipeline') page = <Pipeline route={route} />
  else if (!isCand && p === '/r/compare') page = <Compare route={route} />
  else page = <Empty title="Page not found" body="That page does not exist in your workspace." action={<a className="btn-primary" href={isCand ? '#/c' : '#/r'}>Go to dashboard</a>} />

  return (
    <ToastProvider>
      <a href="#main" className="sr-only focus:not-sr-only focus:fixed focus:top-2 focus:left-2 focus:z-[70] focus:bg-white focus:px-4 focus:py-2 focus:rounded-lg focus:shadow-pop">Skip to content</a>
      <Shell session={session} path={p} onLogout={logout}>{page}</Shell>
    </ToastProvider>
  )
}
