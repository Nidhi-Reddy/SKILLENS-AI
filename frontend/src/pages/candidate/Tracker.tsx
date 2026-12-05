import React, { useState } from 'react'
import { Plus, Trash2, ExternalLink, Calendar, MapPin } from 'lucide-react'
import { api, ApiError, TrackerItem } from '../../lib/api'
import { taskEnd, taskStart } from '../../lib/telemetry'
import { Badge, Card, ErrorNote, Field, Modal, PageHeader, Skeleton, useAsync, useToast, cx, fmtDate } from '../../components/ui'

const COLS = [{ id: 'SAVED', label: 'Saved', tone: 'bg-slate-400' }, { id: 'APPLIED', label: 'Applied', tone: 'bg-brand-500' }, { id: 'INTERVIEW', label: 'Interview', tone: 'bg-amber-500' }, { id: 'OFFER', label: 'Offer', tone: 'bg-emerald-600' }, { id: 'REJECTED', label: 'Closed', tone: 'bg-rose-500' }]
const blank = { company: '', role: '', url: '', location: '', status: 'APPLIED', applied_on: '', notes: '' }

export default function Tracker() {
  const { data, error, loading, reload, setData } = useAsync(() => api.tracker(), [])
  const [edit, setEdit] = useState<(typeof blank & { id?: string }) | null>(null); const [formErr, setFormErr] = useState<string | null>(null); const [drag, setDrag] = useState<string | null>(null)
  const toast = useToast()
  if (loading) return <div className="space-y-4"><Skeleton className="h-10 w-60" /><Skeleton className="h-80" /></div>
  if (error || !data) return <ErrorNote error={error} onRetry={reload} />

  const move = async (it: TrackerItem, status: string) => {
    if (it.source === 'PLATFORM' || it.status === status) return
    setData(data.map(x => x.id === it.id ? { ...x, status } : x))
    try { await api.updateTracker(it.id, { status }) } catch (e) { toast.push('error', e instanceof ApiError ? e.message : 'Could not move'); reload() }
  }
  const save = async () => {
    if (!edit) return; setFormErr(null); taskStart('add_tracker_entry')
    const body = { company: edit.company, role: edit.role, url: edit.url || null, location: edit.location || null, status: edit.status, applied_on: edit.applied_on || null, notes: edit.notes || null }
    try {
      if (edit.id) { const r = await api.updateTracker(edit.id, body); setData(data.map(x => x.id === r.id ? r : x)) } else { const r = await api.addTracker(body); setData([...data, r]) }
      taskEnd('add_tracker_entry', true); setEdit(null)
    } catch (e) { taskEnd('add_tracker_entry', false); setFormErr(e instanceof ApiError ? e.message : 'Could not save') }
  }
  const remove = async (id: string) => { await api.deleteTracker(id); setData(data.filter(x => x.id !== id)); setEdit(null); toast.push('info', 'Removed from tracker') }

  return (
    <div>
      <PageHeader title="Job Tracker" subtitle="Every application in one board: jobs you applied to through SkillLens appear automatically, and you can add roles from anywhere else."
        actions={<button className="btn-primary" onClick={() => setEdit({ ...blank })}><Plus className="h-4 w-4" aria-hidden />Add application</button>} />
      <div className="flex gap-4 overflow-x-auto pb-4 scroll-thin" role="list" aria-label="Application stages">
        {COLS.map(col => {
          const items = data.filter(x => x.status === col.id)
          return (
            <div key={col.id} role="listitem" className={cx('w-[290px] shrink-0 rounded-xl bg-slate-100/70 p-3 transition-colors', drag === col.id && 'bg-brand-50 ring-2 ring-brand-200')}
              onDragOver={e => { e.preventDefault(); setDrag(col.id) }} onDragLeave={() => setDrag(null)}
              onDrop={e => { e.preventDefault(); setDrag(null); const it = data.find(x => x.id === e.dataTransfer.getData('text/plain')); if (it) void move(it, col.id) }}>
              <div className="flex items-center gap-2 px-1 mb-3"><span className={cx('h-2.5 w-2.5 rounded-full', col.tone)} aria-hidden /><h2 className="text-sm font-bold text-slate-900">{col.label}</h2><span className="text-xs font-semibold text-slate-600">{items.length}</span></div>
              <ul className="space-y-3 min-h-[60px]">
                {items.map(it => (
                  <li key={it.id} draggable={it.source === 'EXTERNAL'} onDragStart={e => e.dataTransfer.setData('text/plain', it.id)}>
                    <Card className={cx('!p-4', it.source === 'EXTERNAL' && 'cursor-grab')}>
                      <div className="flex items-start justify-between gap-2"><div className="min-w-0"><p className="font-bold text-slate-900 truncate">{it.role}</p><p className="text-sm text-slate-600 truncate">{it.company}</p></div>{it.source === 'PLATFORM' && <Badge tone="brand">SkillLens</Badge>}</div>
                      <div className="mt-2 space-y-1 text-xs text-slate-600">
                        {it.applied_on && <p className="flex items-center gap-1.5"><Calendar className="h-3 w-3" aria-hidden />{fmtDate(it.applied_on)}</p>}
                        {it.location && <p className="flex items-center gap-1.5"><MapPin className="h-3 w-3" aria-hidden />{it.location}</p>}
                        {it.platform_status && it.platform_status !== it.status && <p className="font-semibold text-slate-800">Recruiter status: {it.platform_status.toLowerCase()}</p>}
                      </div>
                      {it.notes && <p className="text-xs text-slate-700 mt-2 line-clamp-2">{it.notes}</p>}
                      <div className="flex items-center gap-2 mt-3">
                        {it.source === 'EXTERNAL' ? (<>
                          <label className="sr-only" htmlFor={`mv-${it.id}`}>Move {it.role}</label>
                          <select id={`mv-${it.id}`} className="input !min-h-[32px] !py-0 text-xs flex-1" value={it.status} onChange={e => void move(it, e.target.value)}>{COLS.map(c => <option key={c.id} value={c.id}>{c.label}</option>)}</select>
                          <button className="btn-secondary btn-sm" onClick={() => setEdit({ id: it.id, company: it.company, role: it.role, url: it.url || '', location: it.location || '', status: it.status, applied_on: it.applied_on || '', notes: it.notes || '' })}>Edit</button>
                          {it.url && <a className="btn-ghost btn-sm !px-2" href={it.url} target="_blank" rel="noopener noreferrer" aria-label={`Open ${it.role} posting`}><ExternalLink className="h-3.5 w-3.5" aria-hidden /></a>}
                        </>) : <a className="btn-secondary btn-sm w-full" href={`#/c/report?job=${it.job_id}`}>View gap report</a>}
                      </div>
                    </Card>
                  </li>
                ))}
              </ul>
            </div>
          )
        })}
      </div>
      <Modal open={!!edit} onClose={() => setEdit(null)} title={edit?.id ? 'Edit application' : 'Add application'}>
        {edit && (
          <div className="space-y-4">
            <div className="grid grid-cols-2 gap-4"><Field label="Company" htmlFor="t-co"><input id="t-co" className="input" value={edit.company} onChange={e => setEdit({ ...edit, company: e.target.value })} /></Field><Field label="Role" htmlFor="t-role"><input id="t-role" className="input" value={edit.role} onChange={e => setEdit({ ...edit, role: e.target.value })} /></Field></div>
            <div className="grid grid-cols-2 gap-4"><Field label="Stage" htmlFor="t-st"><select id="t-st" className="input" value={edit.status} onChange={e => setEdit({ ...edit, status: e.target.value })}>{COLS.map(c => <option key={c.id} value={c.id}>{c.label}</option>)}</select></Field><Field label="Applied on" htmlFor="t-date"><input id="t-date" type="date" className="input" value={edit.applied_on} onChange={e => setEdit({ ...edit, applied_on: e.target.value })} /></Field></div>
            <Field label="Posting link" htmlFor="t-url"><input id="t-url" className="input" placeholder="https://" value={edit.url} onChange={e => setEdit({ ...edit, url: e.target.value })} /></Field>
            <Field label="Location" htmlFor="t-loc"><input id="t-loc" className="input" value={edit.location} onChange={e => setEdit({ ...edit, location: e.target.value })} /></Field>
            <Field label="Notes" htmlFor="t-notes"><textarea id="t-notes" className="input !py-2 min-h-[80px]" value={edit.notes} onChange={e => setEdit({ ...edit, notes: e.target.value })} /></Field>
            <ErrorNote error={formErr} />
            <div className="flex justify-between pt-2">{edit.id ? <button className="btn-ghost text-rose-700" onClick={() => remove(edit.id!)}><Trash2 className="h-4 w-4" aria-hidden />Delete</button> : <span />}<div className="flex gap-2"><button className="btn-ghost" onClick={() => setEdit(null)}>Cancel</button><button className="btn-primary" disabled={!edit.company.trim() || !edit.role.trim()} onClick={save}>Save</button></div></div>
          </div>
        )}
      </Modal>
    </div>
  )
}
