import React, { useEffect } from 'react'
import { api } from '../lib/api'
import { useStore } from '../store/useStore'
import SkillChart from '../components/charts/SkillChart'
import SkillForm from '../components/forms/SkillForm'

export default function SkillsDashboard() {
  const skills = useStore((s) => s.skills)
  const setSkills = useStore((s) => s.setSkills)

  useEffect(() => {
    let mounted = true
    api.getSkills().then((s) => mounted && setSkills(s)).catch(() => {})
    return () => { mounted = false }
  }, [setSkills])

  return (
    <div className="space-y-6">
      <h2 className="text-xl font-medium">Skills Dashboard</h2>
      <SkillChart skills={skills} />
      <SkillForm />
    </div>
  )
}
