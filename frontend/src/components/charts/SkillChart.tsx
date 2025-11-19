import React from 'react'
import { Skill } from '../../types'
import { LineChart, Line, XAxis, YAxis, Tooltip, ResponsiveContainer } from 'recharts'

export default function SkillChart({ skills }: { skills: Skill[] }) {
  // Prepare data: sort by updated_at
  const data = skills
    .slice()
    .sort((a, b) => new Date(a.updated_at).getTime() - new Date(b.updated_at).getTime())
    .map((s) => ({ name: s.name, level: s.level, date: s.updated_at }))

  if (!data.length) return <div className="p-3 bg-white rounded">No skill data</div>

  return (
    <div className="p-3 bg-white rounded">
      <h3 className="font-medium">Skill levels</h3>
      <div style={{ width: '100%', height: 240 }}>
        <ResponsiveContainer>
          <LineChart data={data}>
            <XAxis dataKey="name" />
            <YAxis />
            <Tooltip />
            <Line type="monotone" dataKey="level" stroke="#1e88e5" />
          </LineChart>
        </ResponsiveContainer>
      </div>
    </div>
  )
}
