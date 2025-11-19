import React, { useState } from 'react'
import { api } from '../../lib/api'

export default function HobbyForm() {
  const [name, setName] = useState('')
  const [notes, setNotes] = useState('')
  const [loading, setLoading] = useState(false)

  async function submit(e: React.FormEvent) {
    e.preventDefault()
    setLoading(true)
    try {
      await api.intake({ title: name, description: notes, kind: 'hobby', metadata: { hobby_name: name } })
      setName('')
      setNotes('')
    } catch (err) {
      // Minimal error handling; UI could be improved
      console.error(err)
    } finally { setLoading(false) }
  }

  return (
    <form onSubmit={submit} className="p-3 bg-white rounded shadow-sm space-y-2">
      <div>
        <label className="block text-sm">Hobby</label>
        <input value={name} onChange={e => setName(e.target.value)} className="mt-1 p-2 border rounded w-full" required />
      </div>
      <div>
        <label className="block text-sm">Notes</label>
        <textarea value={notes} onChange={e => setNotes(e.target.value)} className="mt-1 p-2 border rounded w-full" rows={2} />
      </div>
      <div>
        <button className="px-3 py-2 bg-emerald-600 text-white rounded" disabled={loading}>{loading ? 'Logging...' : 'Log Hobby'}</button>
      </div>
    </form>
  )
}
