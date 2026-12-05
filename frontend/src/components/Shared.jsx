import { useState } from 'react'
import { Link, NavLink } from 'react-router-dom'
import { useAuth } from '../contexts/AuthContext'

export function Brand() {
  return <Link className="brand" to="/" aria-label="MediSlot home"><span className="brand-mark">m</span><span>Medi<span className="brand-light">Slot</span></span></Link>
}

export function Header() {
  const { user, logout } = useAuth()
  const [menuOpen, setMenuOpen] = useState(false)
  const links = [['Find a doctor', '/doctors'], ['About', '/about'], ['Contact', '/contact']]
  return <header className="site-header"><div className="container nav-wrap">
    <Brand />
    <nav className="main-nav" aria-label="Main navigation">{links.map(([label, path]) => <NavLink key={path} to={path}>{label}</NavLink>)}</nav>
    <div className="nav-actions">{user ? <><Link className="nav-login" to={`/${user.role}`}>My dashboard</Link><button className="button button-small" onClick={logout}>Log out</button></> : <><Link className="nav-login" to="/login">Log in</Link><Link className="button button-small" to="/register">Create account</Link></>}</div>
    <div className="mobile-nav"><button className="mobile-nav-toggle" aria-label={menuOpen ? 'Close navigation menu' : 'Open navigation menu'} aria-expanded={menuOpen} aria-controls="mobile-navigation" onClick={() => setMenuOpen(!menuOpen)}><span></span><span></span><span></span></button>{menuOpen && <nav id="mobile-navigation" aria-label="Mobile navigation">{links.map(([label, path]) => <Link key={path} to={path} onClick={() => setMenuOpen(false)}>{label}</Link>)}{user ? <><Link to={`/${user.role}`} onClick={() => setMenuOpen(false)}>My dashboard</Link><button onClick={() => { logout(); setMenuOpen(false) }}>Log out</button></> : <><Link to="/login" onClick={() => setMenuOpen(false)}>Log in</Link><Link to="/register" onClick={() => setMenuOpen(false)}>Create account</Link></>}</nav>}</div>
  </div></header>
}

export function Footer() {
  return <footer className="site-footer"><div className="container footer-main"><div><Brand /><p>Better care starts with a little more time.</p></div><div className="footer-links"><Link to="/doctors">Find a doctor</Link><Link to="/about">About us</Link><Link to="/contact">Contact</Link><Link to="/login">Account sign in</Link></div></div><div className="container footer-bottom"><span>© 2025 MediSlot</span><span>Privacy · Terms</span></div></footer>
}

export function PageIntro({ eyebrow, title, copy, className = '' }) {
  return <div className={`page-intro ${className}`}><span className="eyebrow">{eyebrow}</span><h1>{title}</h1>{copy && <p>{copy}</p>}</div>
}

export function DoctorCard({ doctor }) {
  return <article className="doctor-card"><Link className="doctor-image-link" to={`/doctors/${doctor.id}`} aria-label={`View ${doctor.name}`}><img className="doctor-photo" src={doctor.image} alt="" loading="lazy" /></Link><div className="doctor-card-body"><div className="doctor-card-top"><span className="specialty-label">{doctor.specialty}</span></div><h3><Link to={`/doctors/${doctor.id}`}>{doctor.name}</Link></h3><p className="doctor-credentials">{doctor.credentials}</p><div className="doctor-card-bottom"><span>Consultation <strong>${doctor.fee}</strong></span><Link className="text-link" to={`/doctors/${doctor.id}`}>View profile <span aria-hidden="true">→</span></Link></div></div></article>
}

export function SectionHeading({ eyebrow, title, link, to = '/doctors' }) {
  return <div className="section-heading"><div><span className="eyebrow">{eyebrow}</span><h2>{title}</h2></div>{link && <Link className="text-link" to={to}>{link} <span aria-hidden="true">→</span></Link>}</div>
}

export function DemoNotice({ children = 'Demo experience — no real appointments are booked and no account is created.' }) {
  return <div className="demo-notice" role="note"><span aria-hidden="true">ⓘ</span> {children}</div>
}

export function FormField({ label, id, name, type = 'text', ...props }) {
  const fieldId = id || name
  return <label className="form-field" htmlFor={fieldId}>{label}<input id={fieldId} name={name} type={type} {...props} /></label>
}
