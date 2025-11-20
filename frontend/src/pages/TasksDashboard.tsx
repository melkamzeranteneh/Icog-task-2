import React, { useEffect } from 'react'
import { api } from '../lib/api'
import { useStore } from '../store/useStore'
import TasksChart from '../components/charts/TasksChart'
import { toast } from 'react-toastify'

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
        <div className="grid gap-3">
          <div>
            <h3 className="font-semibold">📝 Active Tasks</h3>
            <ul className="space-y-2 mt-2">
              {tasks.filter(t => t.status !== 'done').map((task) => (
                <li key={task.id} className="p-3 bg-card rounded shadow-sm flex items-center justify-between">
                  <div>
                    <div className="font-medium">{task.title} <span className="text-sm text-muted">• {task.type || 'task'}</span></div>
                    <div className="text-sm text-muted">{task.description}</div>
                    <div className="text-xs text-muted">Level: {task.level !== undefined ? task.level : 'N/A'}</div>
                  </div>
                  <div>
                    <label className="inline-flex items-center space-x-2">
                      <input
                        type="checkbox"
                        checked={task.status === 'done'}
                        onChange={() => {
                          api.completeTask(task.id).then(() => {
                            // optimistic UI: update store
                            const updated = tasks.map((t) => (t.id === task.id ? { ...t, status: 'done' } : t))
                            setTasks(updated)
                            toast.success('Task marked complete ✅')
                          }).catch((err) => { toast.error('Failed to mark task: ' + String(err)) })
                        }}
                      />
                      <span className="text-sm">Done</span>
                    </label>
                  </div>
                </li>
              ))}
            </ul>
          </div>

          <div>
            <h3 className="font-semibold">✅ Completed</h3>
            <ul className="space-y-2 mt-2">
              {tasks.filter(t => t.status === 'done').map((task) => (
                <li key={task.id} className="p-3 bg-card rounded shadow-sm flex items-center justify-between">
                  <div>
                    <div className="font-medium">{task.title}</div>
                    <div className="text-sm text-muted">{task.description}</div>
                  </div>
                  <div className="text-sm text-muted">Completed</div>
                </li>
              ))}
            </ul>
          </div>
        </div>
      </div>
    </div>
  )
}
