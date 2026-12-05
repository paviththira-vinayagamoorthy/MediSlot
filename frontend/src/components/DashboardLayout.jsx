import { useState } from 'react'
import { NavLink, Outlet, useLocation } from 'react-router-dom'
import { Brand, DemoNotice } from './Shared'
import { useAuth } from '../contexts/AuthContext'

const navigation = {
  patient: [['Overview', '/patient', '⌂'], ['Find doctors', '/patient/doctors', '⌕'], ['Appointments', '/patient/appointments', '▤'], ['Appointment history', '/patient/history', '↺'], ['Profile settings', '/patient/settings', '◉']],
  doctor: [['Overview', '/doctor', '⌂'], ['Appointments', '/doctor/appointments', '▤'], ['Availability', '/doctor/availability', '◷'], ['Profile settings', '/doctor/settings', '◉']],
  admin: [['Overview', '/admin', '⌂'], ['Doctors', '/admin/doctors', '♧'], ['Patients', '/admin/patients', '◉'], ['Appointments', '/admin/appointments', '▤']],
}

const roleTitles = { patient: 'Patient space', doctor: 'Doctor portal', admin: 'Admin console' }

export default function DashboardLayout({ role, children, actionError }) {
  const { user, logout } = useAuth()
  const [sidebarOpen, setSidebarOpen] = useState(false)
  const location = useLocation()
  const pageTitle = navigation[role].find(([, path]) => location.pathname === path)?.[0] ?? roleTitles[role]
  return <div className="dashboard-shell">
    <aside className={`dashboard-sidebar ${sidebarOpen ? 'sidebar-open' : ''}`}>
      <div className="sidebar-brand"><Brand /></div><div className="sidebar-role"><span>{roleTitles[role]}</span></div>
      <nav className="sidebar-nav" aria-label={`${roleTitles[role]} navigation`}>{navigation[role].map(([label, path, icon]) => <NavLink end={path === `/${role}`} key={path} to={path} onClick={() => setSidebarOpen(false)}><span aria-hidden="true" className="sidebar-icon">{icon}</span>{label}</NavLink>)}</nav>
      <div className="sidebar-help"><span className="help-mark">?</span><p>Signed in as</p><small>{user?.email}</small></div>
      <button className="sidebar-back" onClick={logout}>Log out</button>
    </aside>
    {sidebarOpen && <button className="sidebar-backdrop" onClick={() => setSidebarOpen(false)} aria-label="Close navigation" />}
    <main className="dashboard-main"><header className="dashboard-topbar"><button className="sidebar-toggle" onClick={() => setSidebarOpen(!sidebarOpen)} aria-label={sidebarOpen ? 'Close sidebar' : 'Open sidebar'}>{sidebarOpen ? '×' : '☰'}</button><div className="topbar-title">{pageTitle}</div><div className="topbar-right"><span className="topbar-date">{user?.full_name}</span><span className="avatar">{user?.full_name.split(' ').map((word) => word[0]).join('')}</span></div></header><div className="dashboard-content"><DemoNotice>Live account information. Do not treat this service as medical advice.</DemoNotice>{actionError && <p className="form-message" role="alert">{actionError}</p>}{children || <Outlet />}</div></main>
  </div>
}
