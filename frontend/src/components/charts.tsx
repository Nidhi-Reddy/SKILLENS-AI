import React from 'react'

export function BarRows({ rows, max, tone = '#5B3DE0', suffix = '' }: { rows: { label: string; value: number; note?: string }[]; max?: number; tone?: string; suffix?: string }) {
  const m = max ?? Math.max(1, ...rows.map(r => r.value))
  return (
    <ul className="space-y-3">
      {rows.map(r => (
        <li key={r.label}>
          <div className="flex justify-between text-sm mb-1"><span className="font-medium text-slate-800 truncate pr-3">{r.label}</span><span className="text-slate-600 tabular-nums">{r.note ?? `${r.value}${suffix}`}</span></div>
          <div className="h-2 rounded-full bg-slate-100 overflow-hidden"><div className="h-full rounded-full" style={{ width: `${Math.max(2, (r.value / m) * 100)}%`, background: tone }} /></div>
        </li>
      ))}
    </ul>
  )
}

export function Donut({ parts, size = 150, stroke = 22, center }: { parts: { label: string; value: number; color: string }[]; size?: number; stroke?: number; center?: React.ReactNode }) {
  const total = parts.reduce((a, p) => a + p.value, 0) || 1
  const r = (size - stroke) / 2, c = 2 * Math.PI * r
  let acc = 0
  return (
    <div className="flex items-center gap-6 flex-wrap">
      <div className="relative" style={{ width: size, height: size }} role="img" aria-label={parts.map(p => `${p.label} ${p.value}`).join(', ')}>
        <svg width={size} height={size} className="-rotate-90">
          <circle cx={size / 2} cy={size / 2} r={r} fill="none" stroke="#EEF0F6" strokeWidth={stroke} />
          {parts.filter(p => p.value > 0).map(p => {
            const len = (p.value / total) * c
            const el = <circle key={p.label} cx={size / 2} cy={size / 2} r={r} fill="none" stroke={p.color} strokeWidth={stroke} strokeDasharray={`${Math.max(0, len - 2)} ${c}`} strokeDashoffset={-acc} />
            acc += len
            return el
          })}
        </svg>
        <div className="absolute inset-0 flex items-center justify-center text-center">{center}</div>
      </div>
      <ul className="space-y-1.5 text-sm">
        {parts.map(p => <li key={p.label} className="flex items-center gap-2"><span className="h-3 w-3 rounded-sm" style={{ background: p.color }} aria-hidden /><span className="text-slate-700">{p.label}</span><span className="font-bold text-slate-900 tabular-nums">{p.value}</span></li>)}
      </ul>
    </div>
  )
}

export function Radar({ axes, size = 260 }: { axes: { label: string; value: number }[]; size?: number }) {
  const n = axes.length
  if (n < 3) return null
  const cx = size / 2, cy = size / 2, R = size / 2 - 52
  const pt = (i: number, v: number) => { const a = (Math.PI * 2 * i) / n - Math.PI / 2; return [cx + Math.cos(a) * R * v, cy + Math.sin(a) * R * v] as const }
  const poly = axes.map((a, i) => pt(i, Math.max(0.04, Math.min(1, a.value))).join(',')).join(' ')
  return (
    <svg viewBox={`0 0 ${size} ${size}`} className="w-full max-w-[300px] mx-auto" role="img" aria-label={axes.map(a => `${a.label} ${Math.round(a.value * 100)} percent`).join(', ')}>
      {[0.25, 0.5, 0.75, 1].map(g => <polygon key={g} points={axes.map((_, i) => pt(i, g).join(',')).join(' ')} fill="none" stroke="#E2E6F0" />)}
      {axes.map((_, i) => <line key={i} x1={cx} y1={cy} x2={pt(i, 1)[0]} y2={pt(i, 1)[1]} stroke="#E2E6F0" />)}
      <polygon points={poly} fill="rgba(91,61,224,.16)" stroke="#5B3DE0" strokeWidth={2} />
      {axes.map((a, i) => { const [x, y] = pt(i, 1.2); return <text key={a.label} x={x} y={y} fontSize="10.5" fontWeight="600" fill="#475569" textAnchor={x < cx - 4 ? 'end' : x > cx + 4 ? 'start' : 'middle'} dominantBaseline="middle">{a.label.length > 14 ? a.label.slice(0, 13) + '…' : a.label}</text> })}
    </svg>
  )
}

export function Sparkline({ values, w = 140, h = 36, color = '#5B3DE0' }: { values: number[]; w?: number; h?: number; color?: string }) {
  if (values.length < 2) return null
  const mx = Math.max(...values), mn = Math.min(...values), span = mx - mn || 1
  const pts = values.map((v, i) => `${(i / (values.length - 1)) * w},${h - 3 - ((v - mn) / span) * (h - 6)}`).join(' ')
  return <svg width={w} height={h} aria-hidden><polyline points={pts} fill="none" stroke={color} strokeWidth={2} strokeLinejoin="round" strokeLinecap="round" /></svg>
}
