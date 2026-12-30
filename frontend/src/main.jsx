import React, { useEffect, useState } from 'react'
import { createRoot } from 'react-dom/client'

const API = import.meta.env.VITE_API_URL || 'http://localhost:8000'

function App() {
  const [resources, setResources] = useState([])
  const [incidents, setIncidents] = useState([])
  const [token, setToken] = useState(localStorage.getItem('dr_token') || '')
  const [user, setUser] = useState(null)
  const [auth, setAuth] = useState({ name: '', email: '', password: '', role: 'coordinator' })
  const [incident, setIncident] = useState({ title: '', location: '', severity: 'critical', description: '' })
  const [msg, setMsg] = useState('')

  const refresh = async () => {
    const [r, i] = await Promise.all([
      fetch(`${API}/api/v1/resources`).then(x => x.json()).catch(() => []),
      fetch(`${API}/api/v1/incidents`).then(x => x.json()).catch(() => []),
    ])
    setResources(Array.isArray(r) ? r : [])
    setIncidents(Array.isArray(i) ? i : [])
  }

  useEffect(() => { refresh() }, [])

  const register = async (e) => {
    e.preventDefault()
    const res = await fetch(`${API}/api/v1/auth/register`, {
      method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(auth)
    })
    const data = await res.json()
    if (!res.ok) { setMsg(data.detail || 'Registration failed'); return }
    setToken(data.access_token); setUser(data.user)
    localStorage.setItem('dr_token', data.access_token)
    setMsg(`Signed in as ${data.user.name} (${data.user.role})`)
  }

  const submitIncident = async (e) => {
    e.preventDefault()
    const res = await fetch(`${API}/api/v1/incidents`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', Authorization: `Bearer ${token}` },
      body: JSON.stringify(incident)
    })
    if (!res.ok) { setMsg('Sign in first to submit an incident report.'); return }
    setIncident({ title: '', location: '', severity: 'medium', description: '' })
    setMsg('Incident reported.'); refresh()
  }

  return (
    <div style={{ fontFamily: 'system-ui, sans-serif', background: '#0f172a', color: '#f1f5f9', minHeight: '100vh', padding: '1.5rem' }}>
      <div style={{ maxWidth: 1050, margin: '0 auto' }}>
        <h1>Disaster Relief Management Platform</h1>
        <p style={{ color: '#94a3b8' }}>FastAPI + React + PostgreSQL + JWT + AWS S3</p>
        {msg && <div style={{ background: '#1e293b', padding: '0.6rem 1rem', borderRadius: 8, marginBottom: '1rem' }}>{msg}</div>}

        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(300px, 1fr))', gap: '1rem', marginBottom: '1.5rem' }}>
          <form onSubmit={register} style={{ background: '#1e293b', padding: '1rem', borderRadius: 10, display: 'grid', gap: '0.5rem' }}>
            <h3 style={{ margin: 0 }}>{user ? `Active: ${user.name}` : 'Quick Sign Up'}</h3>
            <input placeholder="Name" value={auth.name} onChange={e => setAuth({ ...auth, name: e.target.value })} required />
            <input placeholder="Email" type="email" value={auth.email} onChange={e => setAuth({ ...auth, email: e.target.value })} required />
            <input placeholder="Password" type="password" value={auth.password} onChange={e => setAuth({ ...auth, password: e.target.value })} required />
            <select value={auth.role} onChange={e => setAuth({ ...auth, role: e.target.value })}>
              <option value="coordinator">Coordinator</option>
              <option value="volunteer">Volunteer</option>
            </select>
            <button type="submit" style={{ background: '#38bdf8', border: 'none', padding: '0.55rem', borderRadius: 6, fontWeight: 600 }}>Register &amp; Get JWT</button>
          </form>

          <form onSubmit={submitIncident} style={{ background: '#1e293b', padding: '1rem', borderRadius: 10, display: 'grid', gap: '0.5rem' }}>
            <h3 style={{ margin: 0 }}>Report Incident</h3>
            <input placeholder="Title" value={incident.title} onChange={e => setIncident({ ...incident, title: e.target.value })} required />
            <input placeholder="Location" value={incident.location} onChange={e => setIncident({ ...incident, location: e.target.value })} required />
            <select value={incident.severity} onChange={e => setIncident({ ...incident, severity: e.target.value })}>
              <option value="low">Low</option>
              <option value="medium">Medium</option>
              <option value="critical">Critical</option>
            </select>
            <textarea placeholder="Description" value={incident.description} onChange={e => setIncident({ ...incident, description: e.target.value })} />
            <button type="submit" style={{ background: '#f87171', border: 'none', padding: '0.55rem', borderRadius: 6, fontWeight: 600 }}>Submit Report</button>
          </form>
        </div>

        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(300px, 1fr))', gap: '1rem' }}>
          <div style={{ background: '#1e293b', padding: '1rem', borderRadius: 10 }}>
            <h3 style={{ marginTop: 0 }}>Relief Resources ({resources.length})</h3>
            {resources.map(r => (
              <div key={r.id} style={{ borderBottom: '1px solid #334155', padding: '0.4rem 0' }}>
                <strong>{r.item_name}</strong> ({r.quantity}) — {r.location} [{r.status}]
              </div>
            ))}
          </div>
          <div style={{ background: '#1e293b', padding: '1rem', borderRadius: 10 }}>
            <h3 style={{ marginTop: 0 }}>Incident Feed ({incidents.length})</h3>
            {incidents.map(i => (
              <div key={i.id} style={{ borderBottom: '1px solid #334155', padding: '0.4rem 0' }}>
                <strong>{i.title}</strong> ({i.severity}) — {i.location}
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  )
}

createRoot(document.getElementById('root')).render(<App />)
