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
        <h2 className="text-xl font-medium">Add Entry</h2>
        <IdeaForm />
      </section>
      <section>
        <h2 className="text-xl font-medium">Quick Tasks ✨</h2>
        <p className="text-sm text-slate-600">Newly extracted tasks appear below — click Tasks to manage them.</p>
        <div className="mt-3">
          <ul className="space-y-2">
            {useStore((s) => s.tasks).slice(0,3).map((t) => (
              <li key={t.id} className="p-3 bg-card rounded">
                <div className="font-medium">{t.title}</div>
                <div className="text-sm text-muted">{t.description}</div>
              </li>
            ))}
          </ul>
        </div>
      </section>
    </div>
  )
}
