// Shared types mirroring backend models. Keep in sync with backend `models.py`.
export type Task = {
  id: string
  title: string
  description?: string | null
  created_at: string
  status: string
  source: string
}

export type Skill = {
  id: string
  name: string
  level: number
  updated_at: string
}

export type Hobby = {
  id: string
  name: string
  notes?: string | null
  logged_at: string
}

export type Memory = {
  skills: Skill[]
  tasks: Task[]
  hobbies: Hobby[]
  preferences: Record<string, any>
}
