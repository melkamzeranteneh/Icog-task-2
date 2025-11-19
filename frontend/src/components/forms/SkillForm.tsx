import React, { useState } from 'react'
import { api } from '../../lib/api'

export default function SkillForm() {
  const [name, setName] = useState('')
  const [loading, setLoading] = useState(false)

  async function submit(e: React.FormEvent) {
    e.preventDefault()
    setLoading(true)
    try {
      // For skills we use metadata to hint the workflow
      await api.intake({ title: `Skill: ${name}`, description: `Practice ${name}`, kind: 'skill', metadata: { skill_name: name } })
      setName('')
    } catch (err) {
      console.error(err)
    } finally { setLoading(false) }
  }

  return (
    <form onSubmit={submit} className="p-3 bg-white rounded shadow-sm">
      <div>
        <label className="block text-sm">Skill name</label>
        <input value={name} onChange={e => setName(e.target.value)} className="mt-1 p-2 border rounded w-full" required />
      </div>
      <div className="mt-2">
        <button className="px-3 py-2 bg-indigo-600 text-white rounded" disabled={loading}>{loading ? 'Saving...' : 'Add / Update Skill'}</button>
      </div>
    </form>
  )
}
