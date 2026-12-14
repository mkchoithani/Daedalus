import { useEffect, useState } from 'react'

/** Whether a GLB exists. A missing file must give a placeholder, not a loader crash. */
export function useGlbStatus(url: string | null): 'checking' | 'ready' | 'missing' {
  const [state, setState] = useState<{ url: string | null; status: 'checking' | 'ready' | 'missing' }>({ url: null, status: 'checking' })
  useEffect(() => {
    if (!url) return
    let live = true
    fetch(url, { method: 'HEAD' })
      .then(r => {
        const type = r.headers.get('content-type') ?? ''
        if (live) setState({ url, status: r.ok && !type.includes('text/html') ? 'ready' : 'missing' })
      })
      .catch(() => live && setState({ url, status: 'missing' }))
    return () => { live = false }
  }, [url])
  if (!url) return 'missing'
  return state.url === url ? state.status : 'checking'
}
