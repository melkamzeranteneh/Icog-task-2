import React from 'react'
import { BrowserRouter, Routes, Route, Link } from 'react-router-dom'
import Home from './pages/Home'
import SkillsDashboard from './pages/SkillsDashboard'
import HobbiesDashboard from './pages/HobbiesDashboard'
import TasksDashboard from './pages/TasksDashboard'
import Recommendations from './pages/Recommendations'
import { ToastContainer } from 'react-toastify'
import 'react-toastify/dist/ReactToastify.css'

export default function App() {
  return (
    <BrowserRouter>
      <div className="container">
        <header className="py-4 flex items-center justify-between">
          <h1 className="text-2xl font-semibold">🚀 Skill & Career Tracker</h1>
          <nav className="space-x-4">
            <Link className="nav-link" to="/">Home</Link>
            <Link className="nav-link" to="/skills">Skills</Link>
            <Link className="nav-link" to="/tasks">Tasks</Link>
            <Link className="nav-link" to="/hobbies">Hobbies</Link>
            <Link className="nav-link" to="/recommendations">Recommendations</Link>
          </nav>
        </header>
        <main>
          <Routes>
            <Route path="/" element={<Home />} />
            <Route path="/skills" element={<SkillsDashboard />} />
            <Route path="/tasks" element={<TasksDashboard />} />
            <Route path="/hobbies" element={<HobbiesDashboard />} />
            <Route path="/recommendations" element={<Recommendations />} />
          </Routes>
        </main>
        <ToastContainer position="top-right" />
      </div>
    </BrowserRouter>
  )
}
