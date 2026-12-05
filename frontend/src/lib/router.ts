import { useEffect, useState, useCallback } from 'react'

function parse(): { path: string; query: URLSearchParams } {
  const raw = window.location.hash.replace(/^#/, '') || '/'
  const [path, qs] = raw.split('?')
  return { path: path || '/', query: new URLSearchParams(qs || '') }
}

export function navigate(to: string) {
  if (window.location.hash.replace(/^#/, '') === to) return
  window.location.hash = to
}

export function useRoute() {
  const [route, setRoute] = useState(parse())
  useEffect(() => {
    const on = () => { setRoute(parse()); window.scrollTo({ top: 0 }) }
    window.addEventListener('hashchange', on)
    return () => window.removeEventListener('hashchange', on)
  }, [])
  const setQuery = useCallback((k: string, v: string | null) => {
    const q = new URLSearchParams(window.location.hash.split('?')[1] || '')
    if (v === null || v === '') q.delete(k); else q.set(k, v)
    const path = window.location.hash.replace(/^#/, '').split('?')[0] || '/'
    const s = q.toString()
    window.location.hash = s ? `${path}?${s}` : path
  }, [])
  return { ...route, setQuery }
}

export type Route = ReturnType<typeof useRoute>
