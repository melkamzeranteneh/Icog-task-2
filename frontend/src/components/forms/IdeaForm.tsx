import React, { useState } from 'react'
import { api } from '../../lib/api'
import { toast } from 'react-toastify'
import { useStore } from '../../store/useStore'

export default function IdeaForm() {
  const [title, setTitle] = useState('')
  const [description, setDescription] = useState('')
  // We no longer ask user to choose kind. The backend LLM will classify diary text.
  const [kind] = useState<'idea'|'task'|'skill'|'hobby'>('idea')
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [recommendations, setRecommendations] = useState<Array<any>>([])
  const setGlobalRecommendations = useStore((s) => s.setRecommendations)

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault()
    setError(null)
    setLoading(true)
    try {
      // Send diary-like payload. Backend will classify and extract using LLM
      // and return generated tasks + project recommendations.
      const res = await api.intake({ title, description })
      // res is expected to include `recommendations` and `generated_tasks`.
      const recs = res.recommendations || []
      setRecommendations(recs)
      setGlobalRecommendations(recs)
      toast.success('Data saving successful ✅')
      setTitle('')
      setDescription('')
    } catch (err: any) {
      const msg = err?.message || String(err)
      setError(msg)
      toast.error('Failed to save data: ' + msg)
    } finally { setLoading(false) }
  }

  return (
    <form onSubmit={handleSubmit} className="space-y-3 p-4 bg-card rounded shadow-sm">
      <div>
        <label className="block text-sm font-medium">Diary entry (short)</label>
        <input placeholder="Write a short diary-style note or idea" value={title} onChange={e => setTitle(e.target.value)} className="mt-1 p-2 border rounded w-full bg-input text-primary" required />
      </div>
      <div>
        <label className="block text-sm font-medium">Description</label>
        <textarea value={description} onChange={e => setDescription(e.target.value)} className="mt-1 p-2 border rounded w-full" rows={3} />
      </div>
      {error && <div className="text-sm text-red-600">{error}</div>}
      <div>
        <button type="submit" disabled={loading} className="px-4 py-2 bg-action text-white rounded font-medium">
          {loading ? 'Saving...' : 'Save Entry'}
        </button>
      </div>
      {recommendations && recommendations.length > 0 && (
        <div className="mt-3 p-3 bg-card rounded border">
          <h4 className="font-medium">Project recommendations</h4>
          <ul className="mt-2 list-disc list-inside text-sm space-y-2">
            {recommendations.map((r, idx) => (
              <li key={r.id || idx}>
                <div className="font-semibold">{r.title}</div>
                <div className="text-xs text-muted">{r.description}</div>
                <div className="text-xs text-green-300">Est: {r.estimated_time || 'varies'}</div>
              </li>
            ))}
          </ul>
        </div>
      )}
    </form>
  )
}
