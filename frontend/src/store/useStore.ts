import create from 'zustand'
import { Task, Skill, Hobby } from '../types'

type State = {
  tasks: Task[]
  skills: Skill[]
  hobbies: Hobby[]
  loading: boolean
  setLoading: (v: boolean) => void
  setTasks: (t: Task[]) => void
  setSkills: (s: Skill[]) => void
  setHobbies: (h: Hobby[]) => void
}

export const useStore = create<State>((set) => ({
  tasks: [],
  skills: [],
  hobbies: [],
  loading: false,
  setLoading: (v) => set({ loading: v }),
  setTasks: (t) => set({ tasks: t }),
  setSkills: (s) => set({ skills: s }),
  setHobbies: (h) => set({ hobbies: h }),
}))
