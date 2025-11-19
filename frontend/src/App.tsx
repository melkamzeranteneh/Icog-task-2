import React from 'react'
import { BrowserRouter, Routes, Route, Link } from 'react-router-dom'
import Home from './pages/Home'
import SkillsDashboard from './pages/SkillsDashboard'
import HobbiesDashboard from './pages/HobbiesDashboard'
import TasksDashboard from './pages/TasksDashboard'

export default function App() {
  return (
    <BrowserRouter>
      <div className="container">
        <header className="py-4 flex items-center justify-between">
          <h1 className="text-2xl font-semibold">Skill & Career Tracker</h1>
          <nav className="space-x-4">
            <Link to="/">Home</Link>
            <Link to="/skills">Skills</Link>
            <Link to="/tasks">Tasks</Link>
            <Link to="/hobbies">Hobbies</Link>
          </nav>
        </header>
        <main>
          <Routes>
            <Route path="/" element={<Home />} />
            <Route path="/skills" element={<SkillsDashboard />} />
            <Route path="/tasks" element={<TasksDashboard />} />
            <Route path="/hobbies" element={<HobbiesDashboard />} />
          </Routes>
        </main>
      </div>
    </BrowserRouter>
  )
}
