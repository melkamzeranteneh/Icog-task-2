import React, { useEffect } from 'react'
import { api } from '../lib/api'
import { useStore } from '../store/useStore'
import HobbiesChart from '../components/charts/HobbiesChart'
import HobbyForm from '../components/forms/HobbyForm'

export default function HobbiesDashboard() {
  const hobbies = useStore((s) => s.hobbies)
  const setHobbies = useStore((s) => s.setHobbies)

  useEffect(() => {
    let mounted = true
    api.getHobbies().then((h) => mounted && setHobbies(h)).catch(() => {})
    return () => { mounted = false }
  }, [setHobbies])

  return (
    <div className="space-y-6">
      <h2 className="text-xl font-medium">Hobby Dashboard</h2>
      <HobbiesChart hobbies={hobbies} />
      <HobbyForm />
    </div>
  )
}
