import React, { useState } from 'react'
import { LayoutDashboard, FileText, Target, Briefcase, KanbanSquare, GraduationCap, MessagesSquare, Settings, LogOut, Users, Search, GitCompareArrows, Workflow, FlaskConical, Menu, X, ScanEye } from 'lucide-react'
import { Session } from '../lib/api'
import { navigate } from '../lib/router'
import { Avatar, cx } from './ui'

type Item = { to: string; label: string; icon: React.ReactNode }
const ic = 'h-[18px] w-[18px]'
const CANDIDATE_NAV: Item[] = [
  { to: '/c', label: 'Dashboard', icon: <LayoutDashboard className={ic} aria-hidden /> },
  { to: '/c/resume', label: 'Resume & Skills', icon: <FileText className={ic} aria-hidden /> },
  { to: '/c/report', label: 'Skill Gap Report', icon: <Target className={ic} aria-hidden /> },
  { to: '/c/jobs', label: 'Jobs', icon: <Briefcase className={ic} aria-hidden /> },
  { to: '/c/tracker', label: 'Job Tracker', icon: <KanbanSquare className={ic} aria-hidden /> },
  { to: '/c/academy', label: 'Academy', icon: <GraduationCap className={ic} aria-hidden /> },
  { to: '/c/interview', label: 'Practice Interview', icon: <MessagesSquare className={ic} aria-hidden /> },
  { to: '/c/settings', label: 'Profile & Privacy', icon: <Settings className={ic} aria-hidden /> },
]
const RECRUITER_NAV: Item[] = [
  { to: '/r', label: 'Dashboard', icon: <LayoutDashboard className={ic} aria-hidden /> },
  { to: '/r/talent', label: 'Talent Search', icon: <Search className={ic} aria-hidden /> },
  { to: '/r/jobs', label: 'Jobs', icon: <Briefcase className={ic} aria-hidden /> },
  { to: '/r/matching', label: 'Job Matching', icon: <Target className={ic} aria-hidden /> },
  { to: '/r/pipeline', label: 'Pipeline', icon: <Workflow className={ic} aria-hidden /> },
  { to: '/r/compare', label: 'Compare', icon: <GitCompareArrows className={ic} aria-hidden /> },
]
const LAB_NAV: Item[] = [
  { to: '/lab', label: 'Quality Lab', icon: <FlaskConical className={ic} aria-hidden /> },
]

function isActive(path: string, to: string) {
  if (to === '/c' || to === '/r') return path === to
  return path === to || path.startsWith(to + '/')
}

export function Brand({ dark = true }: { dark?: boolean }) {
  return (
    <div className="flex items-center gap-2.5">
      <div className="h-9 w-9 rounded-lg bg-brand-600 flex items-center justify-center shadow-card" aria-hidden>
        <ScanEye className="h-5 w-5 text-white" />
      </div>
      <span className={cx('text-[19px] font-extrabold tracking-tight', dark ? 'text-white' : 'text-slate-900')}>SkillLens</span>
    </div>
  )
}

export default function Shell({ session, path, onLogout, children }: { session: Session; path: string; onLogout: () => void; children: React.ReactNode }) {
  const [open, setOpen] = useState(false)
  const nav = session.role === 'CANDIDATE' ? CANDIDATE_NAV : RECRUITER_NAV
  const roleLabel = session.role === 'CANDIDATE' ? 'Candidate workspace' : 'Recruiter workspace'

  const link = (it: Item) => {
    const active = isActive(path, it.to)
    return (
      <a key={it.to} href={`#${it.to}`} onClick={() => setOpen(false)} aria-current={active ? 'page' : undefined}
        className={cx('flex items-center gap-3 rounded-lg px-3 min-h-[42px] text-sm font-semibold transition-colors',
          active ? 'bg-brand-600 text-white' : 'text-slate-300 hover:bg-ink-800 hover:text-white')}>
        {it.icon}<span>{it.label}</span>
      </a>
    )
  }

  const sidebar = (
    <nav aria-label="Main" className="flex flex-col h-full">
      <div className="px-5 pt-6 pb-5"><Brand /></div>
      <p className="px-6 pb-2 text-xs font-semibold text-slate-400">{roleLabel}</p>
      <div className="px-3 flex flex-col gap-1">{nav.map(link)}</div>
      <p className="px-6 pt-6 pb-2 text-xs font-semibold text-slate-400">Engineering</p>
      <div className="px-3 flex flex-col gap-1">{LAB_NAV.map(link)}</div>
      <div className="mt-auto p-3">
        <div className="rounded-xl bg-ink-800 p-3 flex items-center gap-3">
          <Avatar name={session.name} />
          <div className="min-w-0 flex-1"><p className="text-sm font-semibold text-white truncate">{session.name}</p><p className="text-xs text-slate-400 truncate">{session.role === 'RECRUITER' ? (session.company_name || 'Recruiter') : session.email}</p></div>
          <button onClick={onLogout} className="p-2 rounded-lg text-slate-300 hover:bg-ink-700 hover:text-white" aria-label="Sign out"><LogOut className="h-4 w-4" aria-hidden /></button>
        </div>
      </div>
    </nav>
  )

  return (
    <div className="min-h-screen lg:pl-[256px]">
      <aside className="hidden lg:block fixed inset-y-0 left-0 w-[256px] bg-ink-900 z-30">{sidebar}</aside>
      <header className="lg:hidden sticky top-0 z-30 flex items-center justify-between bg-ink-900 px-4 h-14">
        <Brand />
        <button className="p-2 text-white" onClick={() => setOpen(true)} aria-label="Open menu"><Menu className="h-6 w-6" aria-hidden /></button>
      </header>
      {open && (
        <div className="lg:hidden fixed inset-0 z-50 flex">
          <div className="w-[272px] bg-ink-900 h-full relative">
            <button className="absolute top-4 right-3 p-2 text-white" onClick={() => setOpen(false)} aria-label="Close menu"><X className="h-5 w-5" aria-hidden /></button>
            {sidebar}
          </div>
          <div className="flex-1 bg-ink-950/50" onClick={() => setOpen(false)} />
        </div>
      )}
      <main id="main" className="px-4 sm:px-8 py-6 sm:py-8 max-w-[1320px] mx-auto">{children}</main>
    </div>
  )
}

export const goHome = (s: Session) => navigate(s.role === 'CANDIDATE' ? '/c' : '/r')
