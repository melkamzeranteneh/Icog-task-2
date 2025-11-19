import React, { useEffect } from 'react'
import { api } from '../lib/api'
import { useStore } from '../store/useStore'
import TasksChart from '../components/charts/TasksChart'

export default function TasksDashboard() {
  const tasks = useStore((s) => s.tasks)
  const setTasks = useStore((s) => s.setTasks)

  useEffect(() => {
    let mounted = true
    api.getTasks().then((t) => mounted && setTasks(t)).catch(() => {})
    return () => { mounted = false }
  }, [setTasks])

  return (
    <div className="space-y-6">
      <h2 className="text-xl font-medium">Tasks</h2>
      <TasksChart tasks={tasks} />
      <div>
        <ul className="space-y-2">
          {tasks.map((task) => (
            <li key={task.id} className="p-3 bg-white rounded shadow-sm">
              <div className="font-medium">{task.title}</div>
              <div className="text-sm text-slate-600">{task.description}</div>
            </li>
          ))}
        </ul>
      </div>
    </div>
  )
}
