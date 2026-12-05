import { track } from './telemetry'

const BASE = '/api'
let token: string | null = localStorage.getItem('sl_token')
let onUnauthorized: (() => void) | null = null

export const setToken = (t: string | null) => {
  token = t
  if (t) localStorage.setItem('sl_token', t); else localStorage.removeItem('sl_token')
}
export const getToken = () => token
export const setUnauthorizedHandler = (fn: () => void) => { onUnauthorized = fn }

export class ApiError extends Error {
  status: number
  constructor(message: string, status: number) { super(message); this.status = status }
}

async function request<T>(path: string, init: RequestInit = {}, isForm = false): Promise<T> {
  const headers: Record<string, string> = {}
  if (!isForm) headers['Content-Type'] = 'application/json'
  if (token) headers['Authorization'] = `Bearer ${token}`
  let res: Response
  try {
    res = await fetch(BASE + path, { ...init, headers: { ...headers, ...(init.headers as Record<string, string> | undefined) } })
  } catch {
    track('api_error', { target: path, meta: { status: 0 } })
    throw new ApiError('Cannot reach the SkillLens server. Make sure the backend is running on port 8000.', 0)
  }
  if (!res.ok) {
    let detail = `Request failed (${res.status})`
    try { const j = await res.json(); if (typeof j.detail === 'string') detail = j.detail; else if (Array.isArray(j.detail)) detail = j.detail.map((d: any) => d.msg).join('; ') } catch { /* ignore */ }
    if (res.status === 401 && token) { setToken(null); onUnauthorized?.() }
    if (res.status >= 400) track('api_error', { target: path, meta: { status: res.status } })
    throw new ApiError(detail, res.status)
  }
  if (res.status === 204) return undefined as T
  return res.json() as Promise<T>
}

const get = <T>(p: string) => request<T>(p)
const post = <T>(p: string, body?: unknown) => request<T>(p, { method: 'POST', body: body === undefined ? undefined : JSON.stringify(body) })
const put = <T>(p: string, body?: unknown) => request<T>(p, { method: 'PUT', body: JSON.stringify(body) })
const del = <T>(p: string) => request<T>(p, { method: 'DELETE' })
const qs = (o: Record<string, string | number | boolean | undefined | null>) => {
  const p = new URLSearchParams()
  Object.entries(o).forEach(([k, v]) => { if (v !== undefined && v !== null && v !== '' && v !== false) p.set(k, String(v)) })
  const s = p.toString(); return s ? `?${s}` : ''
}

export const api = {
  // auth
  login: (email: string, password: string) => post<Session>('/auth/login', { email, password }),
  register: (b: { name: string; email: string; password: string; role: string; company_name?: string }) => post<Session>('/auth/register', b),
  demo: (role: string) => post<Session>(`/auth/demo-login/${role}`),
  me: () => get<Omit<Session, 'access_token'>>('/auth/me'),
  // candidate
  profile: () => get<Profile>('/candidates/me'),
  upload: (file: File) => { const f = new FormData(); f.append('file', file); return request<Profile & { skills_found: number }>('/candidates/upload', { method: 'POST', body: f }, true) },
  addSkill: (name: string, level: string) => post<Profile>('/candidates/me/skills', { name, level }),
  removeSkill: (name: string) => del<Profile>(`/candidates/me/skills/${encodeURIComponent(name)}`),
  updateSettings: (b: { is_discoverable?: boolean; headline?: string }) => put<Profile>('/candidates/me/settings', b),
  report: (candidateId: string, jobId: string) => get<ImpactReport>(`/candidates/${candidateId}/report${qs({ job_id: jobId })}`),
  learningPath: (candidateId: string, jobId: string) => get<any>(`/candidates/${candidateId}/learning-path${qs({ job_id: jobId })}`),
  recommendedJobs: () => get<RecommendedJob[]>('/candidates/recommended-jobs'),
  // jobs & applications
  listJobs: () => get<JobSummary[]>('/jobs'),
  getJob: (id: string) => get<any>(`/jobs/${id}`),
  apply: (jobId: string) => post<any>(`/applications/apply/${jobId}`),
  myApplications: () => get<MyApplication[]>('/applications/my-applications'),
  // tracker
  tracker: () => get<TrackerItem[]>('/tracker'),
  addTracker: (b: Partial<TrackerItem>) => post<TrackerItem>('/tracker', b),
  updateTracker: (id: string, b: Partial<TrackerItem>) => put<TrackerItem>(`/tracker/${id}`, b),
  deleteTracker: (id: string) => del<any>(`/tracker/${id}`),
  // academy & interview
  academyOverview: () => get<AcademyOverview>('/academy/overview'),
  academySkill: (s: string) => get<AcademySkill>(`/academy/skills/${encodeURIComponent(s)}`),
  startChallenge: (skill: string, level: number) => post<Challenge>('/academy/challenge', { skill, level }),
  submitChallenge: (skill: string, level: number, answers: Record<string, string>, seconds: number) => post<ChallengeResult>('/academy/submit', { skill, level, answers, seconds }),
  interviewStep: (b: { candidate_id: string; job_id: string; user_answer?: string; last_question_text?: string; last_target_skill?: string; questions_asked: number }) => post<any>('/interview/step', b),
  // recruiter
  recOverview: () => get<RecOverview>('/recruiter/overview'),
  searchCandidates: (p: Record<string, string | number | boolean | undefined>) => get<{ total: number; items: PoolCandidate[] }>(`/recruiter/candidates${qs(p)}`),
  facets: () => get<{ skills: { name: string; count: number }[]; pool_size: number }>('/recruiter/facets'),
  candidateProfile: (id: string) => get<Profile & { raw_text?: string }>(`/candidates/${id}/profile`),
  compare: (job_id: string, candidate_ids: string[]) => post<any>('/recruiter/compare', { job_id, candidate_ids }),
  analyzeJd: (description: string) => post<{ title_guess: string; experience_years: number | null; requirements: JdRequirement[] }>('/jobs/analyze', { description }),
  createJob: (b: any) => post<{ job_id: string }>('/jobs', b),
  myJobs: () => get<RecJob[]>('/jobs/mine'),
  setJobStatus: (id: string, status: string) => put<any>(`/jobs/${id}/status`, { status }),
  jobApplications: (jobId: string) => get<JobApplicant[]>(`/applications/job/${jobId}`),
  updateApplication: (id: string, status: string, notes?: string) => put<any>(`/applications/${id}/status`, { status, recruiter_notes: notes }),
  matching: (jobId: string) => get<MatchingResult>(`/recruiter/matching/${jobId}`),
  downloadResume: async (id: string, name: string) => {
    const res = await fetch(`${BASE}/candidates/${id}/resume-file`, { headers: token ? { Authorization: `Bearer ${token}` } : {} })
    if (!res.ok) throw new ApiError('No resume file is stored for this candidate.', res.status)
    const blob = await res.blob(); const a = document.createElement('a')
    a.href = URL.createObjectURL(blob); a.download = `${name.replace(/\s+/g, '_')}_resume`; a.click(); URL.revokeObjectURL(a.href)
  },
  // quality lab
  codebase: (refresh = false) => get<any>(`/metrics/codebase${qs({ refresh })}`),
  evaluation: () => get<any>('/metrics/evaluation'),
  validation: () => get<any>('/metrics/validation'),
  latestMeasurements: () => get<any>('/metrics/latest'),
  runMeasurements: () => post<any>('/metrics/run'),
  health: () => get<any>('/metrics/system-health'),
  uxSummary: () => get<any>('/ux/summary'),
  susItems: () => get<{ items: string[] }>('/ux/sus/items'),
  submitSus: (answers: number[], comments: string) => post<{ score: number; grade: string }>('/ux/sus', { answers, comments }),
  heuristicItems: () => get<{ items: string[] }>('/ux/heuristics/items'),
  submitHeuristics: (ratings: number[]) => post<{ score: number }>('/ux/heuristics', { ratings }),
  sendEvents: (session_id: string, events: any[]) => post<any>('/ux/events', { session_id, events }),
}

// ---- shared types -------------------------------------------------------------------------
export interface Session { user_id: string; name: string; email: string; role: 'CANDIDATE' | 'RECRUITER' | 'COMPANY_ADMIN' | 'PLATFORM_ADMIN'; company_id: string | null; company_name: string | null; candidate_id: string | null; access_token: string }
export interface Evidence { id: string; source_type: string; text: string; confidence: number; verification_status: string }
export interface Skill { name: string; category: string; proficiency: number; confidence: number; uncertainty: number; verification_status: string; evidence: Evidence[] }
export interface Profile {
  id: string; name: string; email: string | null; phone: string | null; headline: string | null; file_type: string | null; has_resume: boolean; is_discoverable: boolean
  resume_uploaded_at: string | null; summary: string; education: any[]; experience: any[]; projects: any[]; certifications: any[]; links: Record<string, string | null>
  total_experience_years: number; parse_meta: { method?: string; pages?: number; ocr_confidence?: number | null }; skills: Skill[]; skill_names: string[]; verified_count: number; assessments_taken: number; raw_text?: string
}
export interface ReqRow {
  skill: string; category: string; importance: number; required: boolean; min_proficiency: number; status: 'VERIFIED' | 'SUPPORTED' | 'PARTIAL' | 'INSUFFICIENT' | 'MISSING'
  proficiency: number; possession: number; uncertainty: number; verification: string; evidence: { source_type: string; text: string; confidence: number }[]; related_skills: string[]; prerequisites: string[]; resources: { title: string; url: string; kind: string }[]
  action_type: string; recommended_action: string; impact: null | { fit_before: number; fit_after: number; fit_delta: number; rank_before: number; rank_after: number; pool_size: number }
}
export interface ImpactReport {
  candidate_id: string; candidate_name: string; job: { id: string; title: string; location: string; experience_years: number }; fit_score: number; rank: number; pool_size: number; percentile: number
  counts: Record<string, number>; requirements: ReqRow[]; best_next_step: null | { skill: string; fit_delta: number; action: string }; if_all_resolved: { fit_after: number; rank_after: number }; disclaimer: string
}
export interface JobSummary { id: string; title: string; department: string; company: string; location: string; employment_type: string; salary_range: string; description: string; skills: string[] }
export interface RecommendedJob { job_id: string; title: string; company: string; location: string; employment_type: string; fit_score: number; job_match: number; explanation_bullets: string[]; required_skills: string[]; applied: boolean }
export interface MyApplication { id: string; job_id: string; job_title: string; company_name: string; location: string | null; status: string; applied_at: string; updated_at: string; fit_score: number | null; rank: number | null; pool_size: number | null; open_requirements: { skill: string; status: string; action: string }[] }
export interface TrackerItem { id: string; source: 'PLATFORM' | 'EXTERNAL'; company: string; role: string; url: string | null; status: string; platform_status?: string; job_id?: string; notes: string | null; location: string | null; applied_on: string | null; updated_at: string }
export interface AcademySkillRow { name: string; category: string; proficiency: number; uncertainty: number; verification_status: string; bank: string; bank_label: string; total_levels: number; levels_cleared: number; attempts: number; best_score: number }
export interface AcademyOverview { xp: number; player_level: number; xp_into_level: number; xp_per_level: number; streak_days: number; skills: AcademySkillRow[]; badges: { id: string; name: string; description: string; earned: boolean }[]; recent: { skill: string; level: number; score: number; passed: boolean; xp: number; at: string }[] }
export interface AcademyLevel { level: number; name: string; boss: boolean; question_count: number; xp_reward: number; time_limit_seconds: number | null; unlocked: boolean; passed: boolean; best_score: number; attempts: number }
export interface AcademySkill { skill: string; category: string; bank: string; bank_label: string; pass_mark: number; levels: AcademyLevel[]; resources: { title: string; url: string; kind: string }[]; note: string | null }
export interface Challenge { skill: string; level: number; name: string; boss: boolean; time_limit_seconds: number | null; pass_mark: number; xp_reward: number; questions: { id: string; question: string; code: string | null; options: string[] }[] }
export interface ChallengeResult { skill: string; level: number; level_name: string; score: number; correct: number; total: number; passed: boolean; xp_earned: number; total_xp: number; player_level: number; results: { id: string; question: string; code: string | null; chosen: string | null; correct_answer: string; correct: boolean; explanation: string }[]; state: { before: { proficiency: number; uncertainty: number; status: string }; after: { proficiency: number; uncertainty: number; status: string } }; resources: { title: string; url: string }[] }
export interface RecOverview { pool_size: number; candidates_with_verified_skills: number; active_jobs: number; applications: number; by_status: Record<string, number>; recent_applications: { application_id: string; candidate_id: string; candidate_name: string; job_id: string; job_title: string; status: string; applied_at: string }[]; jobs: { id: string; title: string; location: string; status: string; applicants: number }[] }
export interface PoolCandidate { id: string; name: string; email: string | null; headline: string | null; years: number; has_resume: boolean; skill_count: number; verified_count: number; top_skills: { name: string; verified: boolean; proficiency: number }[]; matched_skills: string[]; fit_score: number | null; evidence_strength: number | null; critical_coverage: number | null; uploaded_at: string | null }
export interface JdRequirement { name: string; category: string; importance: number; minimum_proficiency: number; is_required: boolean; evidence_line?: string }
export interface RecJob { id: string; title: string; department: string; location: string; employment_type: string; status: string; salary_range: string; raw_description: string; required_skills: JdRequirement[]; experience_years: number; applicants: number }
export interface JobApplicant { id: string; candidate_id: string; candidate_name: string; email: string; headline: string | null; status: string; recruiter_notes: string | null; applied_at: string; fit_score: number | null; counts: Record<string, number> | null }
export interface MatchingResult { job: { id: string; title: string; location: string }; requirements: { skill: string; required: boolean; importance: number }[]; candidates: { candidate_id: string; name: string; headline: string | null; years: number; fit_score: number; rank: number; cells: { skill: string; status: string; proficiency: number }[]; counts: Record<string, number> }[] }
