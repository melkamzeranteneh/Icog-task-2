import React from 'react'
import { Task } from '../../types'
import { BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer } from 'recharts'

export default function TasksChart({ tasks }: { tasks: Task[] }) {
  // Aggregate by status
  const counts = tasks.reduce<Record<string, number>>((acc, t) => { acc[t.status] = (acc[t.status] || 0) + 1; return acc }, {})
  const data = Object.entries(counts).map(([key, val]) => ({ status: key, count: val }))

  if (!data.length) return <div className="p-3 bg-white rounded">No tasks</div>

  return (
    <div className="p-3 bg-white rounded">
      <h3 className="font-medium">Tasks</h3>
      <div style={{ width: '100%', height: 200 }}>
        <ResponsiveContainer>
          <BarChart data={data}>
            <XAxis dataKey="status" />
            <YAxis allowDecimals={false} />
            <Tooltip />
            <Bar dataKey="count" fill="#10b981" />
          </BarChart>
        </ResponsiveContainer>
      </div>
    </div>
  )
}
