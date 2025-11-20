import { Task, Skill, Hobby, Memory } from '../types'

const BASE = import.meta.env.VITE_API_BASE || 'http://127.0.0.1:8000'

async function safeFetch(path: string, opts?: RequestInit) {
  const res = await fetch(`${BASE}${path}`, { headers: { 'content-type': 'application/json' }, ...opts })
  if (!res.ok) {
    const text = await res.text()
    throw new Error(`API ${res.status} ${text}`)
  }
  return res.json()
}

export const api = {
  getTasks: async (): Promise<Task[]> => safeFetch('/tasks'),
  getSkills: async (): Promise<Skill[]> => safeFetch('/skills'),
  getHobbies: async (): Promise<Hobby[]> => safeFetch('/hobbies'),
  getMemory: async (): Promise<Memory> => safeFetch('/memory'),
  getQuote: async (): Promise<{quote: string}> => safeFetch('/quote'),
  intake: async (payload: { title: string; description?: string; metadata?: any }) =>
    safeFetch('/intake', { method: 'POST', body: JSON.stringify(payload) }),
  completeTask: async (id: string) => safeFetch(`/tasks/${encodeURIComponent(id)}/complete`, { method: 'POST' }),
}
