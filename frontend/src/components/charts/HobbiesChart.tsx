import React from 'react'
import { Hobby } from '../../types'
import { PieChart, Pie, Tooltip, Cell, ResponsiveContainer } from 'recharts'

const COLORS = ['#8884d8', '#82ca9d', '#ffc658', '#ff7f50']

export default function HobbiesChart({ hobbies }: { hobbies: Hobby[] }) {
  // Aggregate by hobby name
  const counts = hobbies.reduce<Record<string, number>>((acc, h) => { acc[h.name] = (acc[h.name] || 0) + 1; return acc }, {})
  const data = Object.entries(counts).map(([name, value]) => ({ name, value }))

  if (!data.length) return <div className="p-3 bg-white rounded">No hobby logs</div>

  return (
    <div className="p-3 bg-white rounded">
      <h3 className="font-medium">Hobby Frequency</h3>
      <div style={{ width: '100%', height: 200 }}>
        <ResponsiveContainer>
          <PieChart>
            <Pie data={data} dataKey="value" nameKey="name" outerRadius={70} label>
              {data.map((entry, index) => (
                <Cell key={`cell-${index}`} fill={COLORS[index % COLORS.length]} />
              ))}
            </Pie>
            <Tooltip />
          </PieChart>
        </ResponsiveContainer>
      </div>
    </div>
  )
}
