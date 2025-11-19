import React, { useState } from 'react'
import { api } from '../../lib/api'

export default function IdeaForm() {
  const [title, setTitle] = useState('')
  const [description, setDescription] = useState('')
  const [kind, setKind] = useState<'idea'|'task'|'skill'|'hobby'>('idea')
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault()
    setError(null)
    setLoading(true)
    try {
      await api.intake({ title, description, kind })
      setTitle('')
      setDescription('')
    } catch (err: any) {
      setError(err.message || String(err))
    } finally { setLoading(false) }
  }

  return (
    <form onSubmit={handleSubmit} className="space-y-3 p-4 bg-white rounded shadow-sm">
      <div>
        <label className="block text-sm font-medium">Kind</label>
        <select value={kind} onChange={e => setKind(e.target.value as any)} className="mt-1 p-2 border rounded w-full">
          <option value="idea">Idea</option>
          <option value="task">Task</option>
          <option value="skill">Skill</option>
          <option value="hobby">Hobby</option>
        </select>
      </div>
      <div>
        <label className="block text-sm font-medium">Title</label>
        <input value={title} onChange={e => setTitle(e.target.value)} className="mt-1 p-2 border rounded w-full" required />
      </div>
      <div>
        <label className="block text-sm font-medium">Description</label>
        <textarea value={description} onChange={e => setDescription(e.target.value)} className="mt-1 p-2 border rounded w-full" rows={3} />
      </div>
      {error && <div className="text-sm text-red-600">{error}</div>}
      <div>
        <button type="submit" disabled={loading} className="px-4 py-2 bg-sky-600 text-white rounded">
          {loading ? 'Saving...' : 'Submit'}
        </button>
      </div>
    </form>
  )
}
