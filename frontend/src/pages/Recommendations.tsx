import React from 'react'
import { useStore } from '../store/useStore'

export default function Recommendations() {
  const recs = useStore((s) => s.recommendations)

  return (
    <div className="space-y-6">
      <h2 className="text-2xl font-semibold">✨ Project Recommendations</h2>
      {recs && recs.length > 0 ? (
        <ul className="space-y-4">
          {recs.map((r: any) => (
            <li key={r.id} className="p-5 bg-card rounded shadow-sm">
              <div className="flex items-baseline justify-between">
                <div className="text-2xl font-semibold">{r.title}</div>
                <div className="text-sm text-muted">{r.estimated_time}</div>
              </div>
              <div className="text-sm text-slate-600 mt-2">{r.description}</div>
              {r.deliverables && r.deliverables.length > 0 && (
                <div className="mt-3">
                  <div className="font-medium">Deliverables</div>
                  <ul className="list-disc list-inside text-sm text-muted">
                    {r.deliverables.map((d: string, i: number) => (
                      <li key={i}>{d}</li>
                    ))}
                  </ul>
                </div>
              )}
              {r.success_criteria && r.success_criteria.length > 0 && (
                <div className="mt-3">
                  <div className="font-medium">Success Criteria</div>
                  <ul className="list-disc list-inside text-sm text-muted">
                    {r.success_criteria.map((s: string, i: number) => (
                      <li key={i}>{s}</li>
                    ))}
                  </ul>
                </div>
              )}
              {r.required_skills && r.required_skills.length > 0 && (
                <div className="mt-3 text-sm text-muted">Skills: {r.required_skills.join(', ')}</div>
              )}
              {r.difficulty_level && (
                <div className="mt-2 text-sm text-muted">Difficulty: {r.difficulty_level}/5</div>
              )}
              {r.rationale && (
                <div className="mt-3 text-sm text-muted">Rationale: {r.rationale}</div>
              )}
            </li>
          ))}
        </ul>
      ) : (
        <div className="p-4 bg-card rounded">No recommendations yet — save an entry to get personalized suggestions.</div>
      )}
    </div>
  )
}
