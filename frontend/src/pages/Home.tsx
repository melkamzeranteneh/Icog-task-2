import React, { useEffect } from 'react'
import IdeaForm from '../components/forms/IdeaForm'
import { api } from '../lib/api'
import { useStore } from '../store/useStore'

export default function Home() {
  const setTasks = useStore((s) => s.setTasks)
  useEffect(() => {
    let mounted = true
    api.getTasks().then((t) => mounted && setTasks(t)).catch(() => {})
    return () => { mounted = false }
  }, [setTasks])

  return (
    <div className="space-y-6">
      <section>
        <h2 className="text-xl font-medium">Add Idea / Task / Skill / Hobby</h2>
        <IdeaForm />
      </section>
      <section>
        <h2 className="text-xl font-medium">Quick Tasks</h2>
        <p className="text-sm text-slate-600">Newly generated tasks appear in Tasks dashboard.</p>
      </section>
    </div>
  )
}
