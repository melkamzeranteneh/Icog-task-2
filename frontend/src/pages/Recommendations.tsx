import React from 'react'
import { useStore } from '../store/useStore'

export default function Recommendations() {
  const recs = useStore((s) => s.recommendations)

  return (
    <div className="space-y-6">
      <h2 className="text-2xl font-semibold">✨ Project Recommendations</h2>
      {recs && recs.length > 0 ? (
        <ul className="space-y-3">
          {recs.map((r: any) => (
            <li key={r.id} className="p-4 bg-card rounded shadow-sm">
              <div className="text-lg font-medium">{r.title} <span className="text-muted">• {r.estimated_time}</span></div>
              <div className="text-sm text-slate-600 mt-1">{r.description}</div>
            </li>
          ))}
        </ul>
      ) : (
        <div className="p-4 bg-card rounded">No recommendations yet — save an entry to get personalized suggestions.</div>
      )}
    </div>
  )
}
