import { createContext, useContext, useEffect, useState } from 'react'
import { Link, Navigate, Outlet, Route, Routes, useNavigate, useParams, useSearchParams } from 'react-router-dom'
import DashboardLayout from './components/DashboardLayout'
import { DoctorCard, Footer, FormField, Header, PageIntro, SectionHeading } from './components/Shared'
import { useAuth } from './contexts/AuthContext'
import { clinicService } from './services/clinicService'

const AppContext = createContext(null)
const useApp = () => useContext(AppContext)
const formatDate = (date) => new Date(`${date}T12:00:00`).toLocaleDateString('en-US', {
  weekday: 'short', month: 'short', day: 'numeric',
})

function useRemote(loader, dependencies = []) {
  const { refreshVersion } = useApp()
  const [data, setData] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [version, setVersion] = useState(0)
  const reload = () => setVersion((value) => value + 1)

  useEffect(() => {
    let active = true
    setLoading(true)
    setError('')
    loader().then((result) => {
      if (active) setData(result)
    }).catch((failure) => {
      if (active) setError(failure.message)
    }).finally(() => {
      if (active) setLoading(false)
    })
    return () => { active = false }
  // The caller supplies stable scalar dependencies for each resource.
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [...dependencies, version, refreshVersion])

  return { data, loading, error, reload }
}

function PublicLayout() {
  return <><Header /><main><Outlet /></main><Footer /></>
}

function Loading({ children = 'Loading…' }) {
  return <p className="form-message" role="status">{children}</p>
}

function ErrorNotice({ message, onRetry }) {
  if (!message) return null
  return <div className="form-message" role="alert">{message}{onRetry && <> <button className="text-link" onClick={onRetry}>Try again</button></>}</div>
}

function HomePage() {
  const specialtiesState = useRemote(() => clinicService.getSpecialties())
  const doctorsState = useRemote(() => clinicService.getDoctors())
  const specialties = specialtiesState.data || []
  const doctors = doctorsState.data || []
  const steps = [['01', 'Find your person', 'Browse trusted clinicians and choose the specialty that feels right.'], ['02', 'Choose your time', 'See appointment options and pick one that fits your day.'], ['03', 'Feel prepared', 'Review your visit details before you meet your doctor.']]
  return <>
    <section className="hero-section"><div className="container hero-grid"><div className="hero-copy"><span className="eyebrow"><span className="status-dot" /> A calmer way to find care</span><h1>Good care,<br /><em>on your time.</em></h1><p>Meet trusted doctors, find a time that works, and feel a little more at ease about your health.</p><div className="hero-actions"><Link className="button" to="/doctors">Find your doctor <span aria-hidden="true">→</span></Link><Link className="quiet-link" to="/about">How MediSlot works</Link></div><div className="hero-proof"><div className="proof-avatars">{doctors.slice(0, 3).map((doctor) => <img key={doctor.id} src={doctor.image} alt="" />)}</div><div><strong>Care that fits real life</strong><span>Thoughtful clinicians, convenient appointments</span></div></div></div><div className="hero-visual"><img src="https://images.unsplash.com/photo-1576091160399-112ba8d25d1d?auto=format&fit=crop&w=1200&q=85" alt="Doctor talking with a patient in a bright, welcoming clinic" /><div className="hero-image-note"><span className="note-icon">✳</span><span><strong>Feel heard, every visit</strong><small>Care that starts with you</small></span></div><span className="hero-image-caption">A little more care, built around you.</span></div></div></section>
    <section className="container trust-strip"><span>CARE THAT PUTS YOU FIRST</span><div><span>✳ Clinician profiles</span><span>◷ Convenient appointments</span><span>♡ Thoughtful, personal care</span></div></section>
    <section className="section-pad"><div className="container"><SectionHeading eyebrow="Find the right care" title="Start with what you need" link="Explore specialties" /><ErrorNotice message={specialtiesState.error} onRetry={specialtiesState.reload} /><div className="specialty-grid">{specialties.map((item) => <Link key={item.id} to={`/doctors?specialty=${encodeURIComponent(item.name)}`} className="specialty-item"><span className="specialty-icon">✳</span><span><strong>{item.name}</strong><small>Explore care</small></span><span className="specialty-arrow">↗</span></Link>)}</div>{specialtiesState.loading && <Loading>Loading specialties…</Loading>}</div></section>
    <section className="section-pad featured-section"><div className="container"><SectionHeading eyebrow="Care, close to home" title="Meet a few of our doctors" link="See all doctors" /><ErrorNotice message={doctorsState.error} onRetry={doctorsState.reload} /><div className="doctor-grid">{doctors.slice(0, 3).map((doctor) => <DoctorCard doctor={doctor} key={doctor.id} />)}</div>{doctorsState.loading && <Loading>Loading doctors…</Loading>}{!doctorsState.loading && !doctorsState.error && doctors.length === 0 && <p className="empty-inline">No doctors are listed yet.</p>}</div></section>
    <section className="section-pad"><div className="container steps-section"><div className="steps-intro"><span className="eyebrow">Simple by design</span><h2>Care shouldn't be<br />complicated.</h2><p>A few thoughtful steps can make getting the care you need feel simpler.</p><Link className="text-link" to="/doctors">Find your doctor <span aria-hidden="true">→</span></Link></div><div className="steps-list">{steps.map(([number, title, copy]) => <div className="step-row" key={number}><span className="step-number">{number}</span><div><h3>{title}</h3><p>{copy}</p></div><span className="step-arrow">↗</span></div>)}</div></div></section>
    <section className="container demo-callout"><div><span className="eyebrow">Your MediSlot account</span><h2>Explore care from every side.</h2><p>Sign in to your patient, doctor, or admin account to access its secure dashboard.</p></div><Link className="button button-light" to="/login">Sign in <span aria-hidden="true">→</span></Link></section>
  </>
}

function DoctorsPage() {
  const [params] = useSearchParams()
  const [query, setQuery] = useState('')
  const [specialty, setSpecialty] = useState(params.get('specialty') || '')
  const specialtiesState = useRemote(() => clinicService.getSpecialties())
  const doctorsState = useRemote(() => clinicService.getDoctors({ specialty, search: query }), [specialty, query])
  const results = doctorsState.data || []
  return <div className="container page-section"><PageIntro eyebrow="The right care, closer" title="Find a doctor" copy="Meet thoughtful, experienced clinicians who make your health feel personal." /><div className="search-panel"><label className="search-input"><span aria-hidden="true">⌕</span><span className="sr-only">Search doctors or care</span><input value={query} onChange={(event) => setQuery(event.target.value)} placeholder="Doctor, specialty, or clinic" /></label><label className="select-field"><span className="sr-only">Filter by specialty</span><select value={specialty} onChange={(event) => setSpecialty(event.target.value)}><option value="">All specialties</option>{(specialtiesState.data || []).map((item) => <option value={item.name} key={item.id}>{item.name}</option>)}</select></label><span className="results-count">{doctorsState.loading ? '…' : `${results.length} ${results.length === 1 ? 'doctor' : 'doctors'}`}</span></div><ErrorNotice message={doctorsState.error || specialtiesState.error} onRetry={doctorsState.reload} />{doctorsState.loading ? <Loading>Loading doctors…</Loading> : <><div className="doctor-grid results-grid">{results.map((doctor) => <DoctorCard doctor={doctor} key={doctor.id} />)}</div>{results.length === 0 && <div className="empty-state"><span>⌕</span><h2>No doctors found</h2><p>Try a different search or specialty.</p><button className="button button-outline" onClick={() => { setQuery(''); setSpecialty('') }}>Clear filters</button></div>}</>}</div>
}

function DoctorDetailsPage() {
  const { user } = useAuth()
  const { refresh } = useApp()
  const { id } = useParams()
  const [doctor, setDoctor] = useState(null)
  const [date, setDate] = useState('')
  const [slot, setSlot] = useState('')
  const [preview, setPreview] = useState(false)
  const [message, setMessage] = useState('')
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState('')
  const slotsState = useRemote(() => date && doctor ? clinicService.getSlots(doctor.id, date) : Promise.resolve([]), [doctor?.id, date])
  useEffect(() => {
    let active = true
    clinicService.getDoctor(id).then((result) => { if (active) setDoctor(result) }).catch((failure) => {
      if (active) setError(failure.message)
    })
    return () => { active = false }
  }, [id])
  if (error) return <div className="container page-section"><ErrorNotice message={error} /><Link to="/doctors" className="text-link">Browse all doctors →</Link></div>
  if (!doctor) return <div className="container page-section"><Loading>Loading doctor profile…</Loading></div>

  const selectedSlot = slotsState.data?.find((item) => item.starts_at === slot)
  const handlePreview = (event) => {
    event.preventDefault()
    if (!selectedSlot) {
      setMessage('Choose an available appointment time to continue.')
      return
    }
    setMessage('')
    setPreview(true)
  }
  const confirmBooking = async () => {
    setSaving(true)
    setMessage('')
    try {
      await clinicService.bookAppointment(doctor.id, slot, 'General consultation')
      setPreview(false)
      setMessage('Your appointment has been booked.')
      refresh()
    } catch (failure) {
      setMessage(failure.message)
    } finally {
      setSaving(false)
    }
  }
  return <div className="container page-section detail-page"><Link to="/doctors" className="back-link">← All doctors</Link><div className="detail-layout"><section className="profile-card"><div className="profile-main"><img src={doctor.image} alt="" /><div><span className="specialty-label">{doctor.specialty}</span><h1>{doctor.name}</h1><p>{doctor.credentials}</p></div></div><div className="profile-meta"><span>⌖ {doctor.location}</span><span>♡ ${doctor.fee} consultation</span></div><div className="profile-about"><h2>About</h2><p>{doctor.bio || 'Professional details are available through the MediSlot care network.'}</p><h2>Qualifications</h2><ul>{doctor.education.map((item) => <li key={item}>{item}</li>)}</ul></div></section><aside className="booking-card"><span className="eyebrow">Make time for your health</span><h2>Choose a visit</h2><p>Availability is provided by this doctor's schedule.</p><form onSubmit={handlePreview}><label className="form-field" htmlFor="appointment-date">Appointment date<input id="appointment-date" type="date" min={new Date().toISOString().slice(0, 10)} value={date} onChange={(event) => { setDate(event.target.value); setSlot(''); setPreview(false) }} required /></label><fieldset className="slot-fieldset"><legend>Available times</legend>{slotsState.loading ? <Loading>Checking availability…</Loading> : <div className="slot-grid">{(slotsState.data || []).map((available) => { const time = new Date(available.starts_at).toLocaleTimeString([], { hour: 'numeric', minute: '2-digit', timeZone: 'UTC' }); return <button type="button" key={available.starts_at} className={`slot-button ${slot === available.starts_at ? 'selected' : ''}`} aria-pressed={slot === available.starts_at} onClick={() => { setSlot(available.starts_at); setPreview(false) }}>{time}</button> })}</div>}{date && !slotsState.loading && !slotsState.error && !slotsState.data?.length && <small>No times are available on this date.</small>}<ErrorNotice message={slotsState.error} onRetry={slotsState.reload} /></fieldset><div className="booking-total"><span>Consultation fee</span><strong>${doctor.fee}</strong></div><button className="button button-full" type="submit">Review appointment <span aria-hidden="true">→</span></button></form>{message && <p className="form-message" role="status">{message}</p>}{preview && <div className="booking-preview" role="status"><strong>Appointment preview</strong><span>{doctor.name}</span><span>{formatDate(date)} · {new Date(slot).toLocaleTimeString([], { hour: 'numeric', minute: '2-digit', timeZone: 'UTC' })}</span><span>${doctor.fee} consultation fee</span>{user?.role === 'patient' ? <button className="button button-full" disabled={saving} onClick={confirmBooking}>{saving ? 'Booking…' : 'Confirm booking'}</button> : user ? <p>Only patient accounts can book appointments.</p> : <Link className="button button-full" to="/login">Sign in as a patient to book</Link>}</div>}</aside></div></div>
}

function AboutPage() {
  return <div className="container page-section"><PageIntro eyebrow="Care, with more thought" title="Healthcare that makes room for you." copy="We believe finding the right care should feel less like a chore and more like a good first step." /><div className="story-grid"><img src="https://images.unsplash.com/photo-1576091160550-2173dba999ef?auto=format&fit=crop&w=1200&q=82" alt="A doctor and patient speaking together in a clinic" /><div><span className="eyebrow">Our point of view</span><h2>People aren't appointments. Care should feel personal.</h2><p>MediSlot brings together clinicians and clear appointment information in one calm, welcoming place.</p><p>Availability and profiles are provided by the MediSlot service. MediSlot does not provide medical advice.</p><Link to="/doctors" className="text-link">Meet our doctors →</Link></div></div></div>
}

function ContactPage() {
  const [submitted, setSubmitted] = useState(false)
  return <div className="container page-section contact-layout"><div><PageIntro eyebrow="We're here to help" title="Let's talk." copy="Questions about MediSlot or need help finding your way around? Send a note." /><div className="contact-detail"><span>✉</span><div><strong>Email our team</strong><p>hello@medislot.example</p></div></div><p className="contact-disclaimer">Please don't share personal health information. MediSlot is not a medical provider.</p></div><form className="contact-form form-card" onSubmit={(event) => { event.preventDefault(); setSubmitted(true) }}><h2>Send us a message</h2>{submitted ? <p className="success-message" role="status">Thanks for reaching out. This form is not connected to a messaging service.</p> : <><FormField id="contact-name" label="Your name" placeholder="Alex Morgan" required /><FormField id="contact-email" label="Email address" type="email" placeholder="you@example.com" required /><label className="form-field" htmlFor="contact-message">Your message<textarea id="contact-message" rows="4" required /></label><button className="button" type="submit">Send message <span aria-hidden="true">→</span></button></>}</form></div>
}

function roleHome(role) {
  return `/${role}`
}

function LoginPage() {
  const { login } = useAuth()
  const navigate = useNavigate()
  const [error, setError] = useState('')
  const [saving, setSaving] = useState(false)
  const submit = async (event) => {
    event.preventDefault()
    setError('')
    setSaving(true)
    const form = new FormData(event.currentTarget)
    try {
      const user = await login({ email: form.get('email'), password: form.get('password') })
      navigate(roleHome(user.role), { replace: true })
    } catch (failure) {
      setError(failure.message)
    } finally {
      setSaving(false)
    }
  }
  return <div className="auth-page"><div className="auth-card"><span className="eyebrow">Welcome back</span><h1>Good to see you.</h1><p>Sign in to your MediSlot account.</p><form onSubmit={submit}><FormField id="login-email" name="email" label="Email address" type="email" autoComplete="email" placeholder="you@example.com" required /><FormField id="login-password" name="password" label="Password" type="password" autoComplete="current-password" placeholder="Your password" required /><ErrorNotice message={error} /><button className="button button-full" type="submit" disabled={saving}>{saving ? 'Signing in…' : 'Log in'}</button></form><p className="auth-footnote">New to MediSlot? <Link to="/register">Create an account</Link></p><p className="auth-fineprint">Your session is kept in memory only and ends when you sign out or the token expires.</p></div></div>
}

function RegisterPage() {
  const { register } = useAuth()
  const navigate = useNavigate()
  const [error, setError] = useState('')
  const [saving, setSaving] = useState(false)
  const submit = async (event) => {
    event.preventDefault()
    setError('')
    setSaving(true)
    const form = new FormData(event.currentTarget)
    const details = {
      full_name: form.get('full_name'),
      email: form.get('email'),
      phone: form.get('phone') || null,
      password: form.get('password'),
    }
    try {
      const user = await register(details)
      navigate(roleHome(user.role), { replace: true })
    } catch (failure) {
      setError(failure.message)
    } finally {
      setSaving(false)
    }
  }
  return <div className="auth-page"><div className="auth-card"><span className="eyebrow">Your care, made simpler</span><h1>Create your account.</h1><p>A few details to get started.</p><form onSubmit={submit}><FormField id="register-name" name="full_name" label="Full name" autoComplete="name" placeholder="Alex Morgan" required /><FormField id="register-email" name="email" label="Email address" type="email" autoComplete="email" placeholder="you@example.com" required /><FormField id="register-phone" name="phone" label="Phone number" type="tel" autoComplete="tel" placeholder="Optional" /><FormField id="register-password" name="password" label="Create a password" type="password" autoComplete="new-password" minLength="12" placeholder="At least 12 characters" required /><ErrorNotice message={error} /><button className="button button-full" type="submit" disabled={saving}>{saving ? 'Creating account…' : 'Create account'}</button></form><p className="auth-footnote">Already have an account? <Link to="/login">Log in</Link></p></div></div>
}

function ProtectedRoute({ role, children }) {
  const { user } = useAuth()
  if (!user) return <Navigate to="/login" replace />
  if (user.role !== role) return <Navigate to={roleHome(user.role)} replace />
  return children
}

function Stat({ label, value, note, icon }) {
  return <article className="stat-card"><span className="stat-icon">{icon}</span><span className="stat-label">{label}</span><strong>{value}</strong><small>{note}</small></article>
}

function AppointmentList({ items, onCancel }) {
  const [cancelId, setCancelId] = useState(null)
  if (!items.length) return <div className="empty-inline"><span>◷</span><p>No appointments to show just yet.</p><Link to="/patient/doctors" className="text-link">Find a doctor →</Link></div>
  return <div className="appointment-list">{items.map((appointment) => <article className="appointment-row" key={appointment.id}><img src={appointment.image} alt="" /><div className="appointment-info"><strong>{appointment.doctor}</strong><span>{appointment.specialty_name} · {appointment.reason || 'Consultation'}</span></div><div className="appointment-date"><strong>{formatDate(appointment.date)}</strong><span>{appointment.time}</span></div><span className={`status-badge status-${appointment.status.toLowerCase()}`}>{appointment.status}</span>{onCancel && ['Pending', 'Confirmed'].includes(appointment.status) && <button className="cancel-link" onClick={() => setCancelId(appointment.id)}>Cancel</button>}{cancelId === appointment.id && <div className="cancel-confirm"><span>Cancel this appointment?</span><button onClick={async () => { await onCancel(appointment.id); setCancelId(null) }}>Yes, cancel</button><button onClick={() => setCancelId(null)}>Keep it</button></div>}</article>)}</div>
}

function PatientOverview() {
  const { user } = useAuth()
  const { data, loading, error, reload } = useRemote(() => clinicService.getPatientAppointments())
  const appointments = data || []
  const { cancelAppointment } = useApp()
  const upcoming = appointments.filter((item) => ['Pending', 'Confirmed'].includes(item.status))
  return <><div className="dashboard-welcome"><div><span className="eyebrow">Your care overview</span><h1>Welcome, {user.full_name.split(' ')[0]}</h1><p>Here's an overview of your care.</p></div><Link className="button" to="/patient/doctors">Find a doctor <span>→</span></Link></div><div className="stats-grid"><Stat label="Upcoming visits" value={upcoming.length} note="On your calendar" icon="◷" /><Stat label="Completed visits" value={appointments.filter((a) => a.status === 'Completed').length} note="Care along the way" icon="✓" /><Stat label="Total visits" value={appointments.length} note="Your appointments" icon="♡" /></div><section className="dashboard-section"><div className="section-heading compact-heading"><div><span className="eyebrow">On your calendar</span><h2>Upcoming appointments</h2></div><Link className="text-link" to="/patient/appointments">See all →</Link></div><ErrorNotice message={error} onRetry={reload} />{loading ? <Loading /> : <AppointmentList items={upcoming} onCancel={cancelAppointment} />}</section><section className="patient-prompt"><span className="prompt-icon">✳</span><div><strong>Looking for a different kind of care?</strong><p>Explore doctors and available appointment times.</p></div><Link to="/patient/doctors" className="text-link">Find a doctor →</Link></section></>
}

function PatientAppointments({ history = false }) {
  const { data, loading, error, reload } = useRemote(() => clinicService.getPatientAppointments())
  const appointments = data || []
  const { cancelAppointment } = useApp()
  const filtered = appointments.filter((item) => history ? ['Completed', 'Cancelled', 'No_show'].includes(item.status) : ['Pending', 'Confirmed'].includes(item.status))
  return <><div className="dashboard-welcome"><div><span className="eyebrow">{history ? 'Your care journey' : 'Your calendar'}</span><h1>{history ? 'Appointment history' : 'Upcoming appointments'}</h1><p>{history ? 'A look back at the care you have received.' : 'Keep track of your upcoming visits.'}</p></div>{!history && <Link className="button" to="/patient/doctors">Book a visit <span>→</span></Link>}</div><section className="dashboard-section"><ErrorNotice message={error} onRetry={reload} />{loading ? <Loading /> : <AppointmentList items={filtered} onCancel={history ? null : cancelAppointment} />}</section></>
}

function DoctorList({ patient = false }) {
  const [query, setQuery] = useState('')
  const [specialty, setSpecialty] = useState('')
  const doctorsState = useRemote(() => clinicService.getDoctors({ specialty, search: query }), [specialty, query])
  const specialtiesState = useRemote(() => clinicService.getSpecialties())
  const results = doctorsState.data || []
  return <><div className="dashboard-welcome"><div><span className="eyebrow">Find your care</span><h1>Find a doctor</h1><p>Browse clinicians and see current availability.</p></div></div><div className="search-panel dashboard-search"><label className="search-input"><span>⌕</span><span className="sr-only">Search doctors</span><input value={query} onChange={(event) => setQuery(event.target.value)} placeholder="Doctor or specialty" /></label><label className="select-field"><span className="sr-only">Filter specialty</span><select value={specialty} onChange={(event) => setSpecialty(event.target.value)}><option value="">All specialties</option>{(specialtiesState.data || []).map((item) => <option key={item.id} value={item.name}>{item.name}</option>)}</select></label></div><ErrorNotice message={doctorsState.error || specialtiesState.error} onRetry={doctorsState.reload} />{doctorsState.loading ? <Loading /> : <><div className="doctor-grid results-grid">{results.map((doctor) => <DoctorCard key={doctor.id} doctor={doctor} />)}</div>{!results.length && <p className="empty-inline">No doctors match that search.</p>}</>}</>
}

function PatientSettings() {
  const { user } = useAuth()
  return <><div className="dashboard-welcome"><div><span className="eyebrow">Your information</span><h1>Profile settings</h1><p>Account details associated with your MediSlot profile.</p></div></div><div className="settings-card"><div className="settings-heading"><span className="avatar avatar-large">{user.full_name.split(' ').map((word) => word[0]).join('')}</span><div><strong>Personal details</strong><p>Profile editing is not yet available through the current API.</p></div></div><div className="settings-fields"><FormField id="patient-name" label="Full name" value={user.full_name} readOnly /><FormField id="patient-email" label="Email address" type="email" value={user.email} readOnly /><FormField id="patient-phone" label="Phone number" value={user.phone || 'Not provided'} readOnly /></div></div></>
}

function DoctorAppointments({ compact = false }) {
  const { data, loading, error, reload } = useRemote(() => clinicService.getDoctorAppointments())
  const appointments = data || []
  const { updateAppointment } = useApp()
  const rows = appointments.filter((item) => item.status !== 'Cancelled').sort((a, b) => a.date.localeCompare(b.date))
  if (loading) return <Loading />
  return <><ErrorNotice message={error} onRetry={reload} />{!rows.length ? <div className="empty-inline">No appointments on your schedule.</div> : <div className="table-wrap"><table className="data-table"><thead><tr><th>Patient</th><th>Date &amp; time</th><th>Reason</th><th>Status</th>{!compact && <th>Actions</th>}</tr></thead><tbody>{rows.map((item) => <tr key={item.id}><td><strong>{item.patient}</strong></td><td>{formatDate(item.date)}<br /><span className="table-muted">{item.time}</span></td><td>{item.reason || 'Consultation'}</td><td><span className={`status-badge status-${item.status.toLowerCase()}`}>{item.status}</span></td>{!compact && <td>  <div className="table-actions">{item.status === 'Pending' && <button onClick={() => updateAppointment(item.id, 'Confirmed')}>Confirm</button>}{item.status === 'Confirmed' && <><button onClick={() => updateAppointment(item.id, 'Completed')}>Complete</button><button onClick={() => updateAppointment(item.id, 'Cancelled')}>Cancel</button></>}{item.status === 'Pending' && <button onClick={() => updateAppointment(item.id, 'Cancelled')}>Cancel</button>}</div></td>}</tr>)}</tbody></table></div>}</>
}

function DoctorOverview() {
  const { user } = useAuth()
  const { data: appointmentData, loading, error, reload } = useRemote(() => clinicService.getDoctorAppointments())
  const appointments = appointmentData || []
  const upcoming = appointments.filter((item) => ['Pending', 'Confirmed'].includes(item.status))
  return <><div className="dashboard-welcome"><div><span className="eyebrow">Your practice</span><h1>Welcome, {user.full_name.split(' ')[0]}</h1><p>Here's what's happening at your practice.</p></div><Link className="button button-outline" to="/doctor/availability">Manage availability</Link></div><div className="stats-grid"><Stat label="Upcoming visits" value={loading ? '…' : upcoming.length} note="Across your schedule" icon="◷" /><Stat label="Completed visits" value={appointments.filter((item) => item.status === 'Completed').length} note="Appointments completed" icon="▤" /></div><ErrorNotice message={error} onRetry={reload} /><section className="dashboard-section"><div className="section-heading compact-heading"><div><span className="eyebrow">Your schedule</span><h2>Upcoming appointments</h2></div><Link className="text-link" to="/doctor/appointments">See all →</Link></div><DoctorAppointments compact /></section></>
}

function DoctorAvailability() {
  const { data, loading, error, reload } = useRemote(() => clinicService.getDoctorAvailability())
  const availability = data || []
  const [message, setMessage] = useState('')
  const [saving, setSaving] = useState(false)
  const days = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']
  const toggle = async (item) => {
    setSaving(true)
    setMessage('')
    try {
      await clinicService.updateAvailability(item.id, { is_available: !item.is_available })
      reload()
      setMessage('Availability updated.')
    } catch (failure) {
      setMessage(failure.message)
    } finally { setSaving(false) }
  }
  const addWindow = async (event) => {
    event.preventDefault()
    setSaving(true)
    setMessage('')
    const formElement = event.currentTarget
    const form = new FormData(formElement)
    try {
      await clinicService.createAvailability({
        day_of_week: Number(form.get('day_of_week')),
        start_time: form.get('start_time'),
        end_time: form.get('end_time'),
        slot_duration_minutes: Number(form.get('slot_duration_minutes')),
      })
      formElement.reset()
      reload()
      setMessage('Availability added.')
    } catch (failure) {
      setMessage(failure.message)
    } finally { setSaving(false) }
  }
  const removeWindow = async (id) => {
    setSaving(true)
    try {
      await clinicService.deleteAvailability(id)
      reload()
      setMessage('Availability removed.')
    } catch (failure) { setMessage(failure.message) } finally { setSaving(false) }
  }
  return <><div className="dashboard-welcome"><div><span className="eyebrow">Your working hours</span><h1>Availability</h1><p>Manage the schedule used for patient appointment slots.</p></div></div><div className="settings-card availability-card"><ErrorNotice message={error} onRetry={reload} />{loading ? <Loading /> : availability.map((item) => <div className="availability-row" key={item.id}><span><strong>{days[item.day_of_week]}</strong><small>{item.start_time.slice(0, 5)} – {item.end_time.slice(0, 5)} · {item.slot_duration_minutes} min slots</small></span><button type="button" disabled={saving} className={`switch ${item.is_available ? 'switch-on' : ''}`} role="switch" aria-checked={item.is_available} aria-label={`${days[item.day_of_week]} ${item.start_time} availability`} onClick={() => toggle(item)}><span /></button><button className="cancel-link" disabled={saving} onClick={() => removeWindow(item.id)}>Remove</button></div>)}{!loading && availability.length === 0 && <p className="empty-inline">No availability windows yet.</p>}<form className="settings-fields" onSubmit={addWindow}><label className="form-field">Day<select name="day_of_week" defaultValue="0">{days.map((day, index) => <option key={day} value={index}>{day}</option>)}</select></label><FormField name="start_time" label="Start time" type="time" required /><FormField name="end_time" label="End time" type="time" required /><label className="form-field">Slot length<select name="slot_duration_minutes" defaultValue="30"><option value="15">15 minutes</option><option value="30">30 minutes</option><option value="60">60 minutes</option></select></label><button className="button" type="submit" disabled={saving}>Add availability</button></form>{message && <p className="form-message" role="status">{message}</p>}</div></>
}

function DoctorSettings() {
  const { user } = useAuth()
  return <><div className="dashboard-welcome"><div><span className="eyebrow">Your practice</span><h1>Profile settings</h1><p>Account details associated with your MediSlot profile.</p></div></div><div className="settings-card"><strong>Professional profile</strong><p>Profile editing is not yet available through the current API.</p><div className="settings-fields"><FormField id="doctor-name" label="Name" value={user.full_name} readOnly /><FormField id="doctor-email" label="Email address" value={user.email} readOnly /></div></div></>
}

function AdminAppointments({ compact = false }) {
  const { data, loading, error, reload } = useRemote(() => clinicService.getAdminAppointments())
  const appointments = data || []
  const { updateAdminAppointment } = useApp()
  if (loading) return <Loading />
  const rows = [...appointments].sort((a, b) => a.date.localeCompare(b.date)).slice(0, compact ? 4 : undefined)
  return <><ErrorNotice message={error} onRetry={reload} />{!rows.length ? <div className="empty-inline">No appointments are available.</div> : <div className="table-wrap"><table className="data-table"><thead><tr><th>Patient</th><th>Doctor</th><th>Date &amp; time</th><th>Visit fee</th><th>Status</th>{!compact && <th>Actions</th>}</tr></thead><tbody>{rows.map((item) => <tr key={item.id}><td><strong>{item.patient}</strong></td><td>{item.doctor}</td><td>{formatDate(item.date)}<br /><span className="table-muted">{item.time}</span></td><td>${item.fee}</td><td><span className={`status-badge status-${item.status.toLowerCase()}`}>{item.status}</span></td>{!compact && <td><select aria-label={`Set status for appointment ${item.id}`} value={item.status.toLowerCase()} onChange={(event) => updateAdminAppointment(item.id, event.target.value)}><option value={item.status.toLowerCase()}>{item.status}</option>{item.status === 'Pending' && <option value="confirmed">Confirmed</option>}{['Pending', 'Confirmed'].includes(item.status) && <option value="cancelled">Cancelled</option>}{item.status === 'Confirmed' && <><option value="completed">Completed</option><option value="no_show">No show</option></>}</select></td>}</tr>)}</tbody></table></div>}</>
}

function AdminDoctors({ compact = false }) {
  const { data, loading, error, reload } = useRemote(() => clinicService.getAdminDoctors())
  const doctors = data || []
  const { updateDoctor } = useApp()
  if (loading) return <Loading />
  const rows = doctors.slice(0, compact ? 4 : undefined)
  return <><ErrorNotice message={error} onRetry={reload} />{!rows.length ? <div className="empty-inline">No doctors are listed yet.</div> : <div className="table-wrap"><table className="data-table"><thead><tr><th>Doctor</th><th>Specialty</th><th>Qualifications</th><th>Visit fee</th>{!compact && <th>Directory status</th>}</tr></thead><tbody>{rows.map((doctor) => <tr key={doctor.id}><td><div className="table-person"><img src={doctor.image} alt="" /><strong>{doctor.name}</strong></div></td><td>{doctor.specialty}</td><td>{doctor.credentials}</td><td>${doctor.fee}</td>{!compact && <td><button className={`status-badge status-toggle ${doctor.is_active ? 'status-confirmed' : 'status-cancelled'}`} onClick={() => updateDoctor(doctor.id, { is_active: !doctor.is_active })}>{doctor.is_active ? 'Active' : 'Paused'}</button></td>}</tr>)}</tbody></table></div>}</>
}

function AdminOverview() {
  const { user } = useAuth()
  const { data: doctorData } = useRemote(() => clinicService.getAdminDoctors())
  const { data: appointmentData } = useRemote(() => clinicService.getAdminAppointments())
  const doctors = doctorData || []
  const appointments = appointmentData || []
  return <><div className="dashboard-welcome"><div><span className="eyebrow">Platform overview</span><h1>Welcome, {user.full_name.split(' ')[0]}</h1><p>A current snapshot of the MediSlot platform.</p></div><span className="admin-date">Live account data</span></div><div className="stats-grid"><Stat label="Registered doctors" value={doctors.length} note="Across all specialties" icon="♧" /><Stat label="Patients" value="—" note="Patient listing API unavailable" icon="◉" /><Stat label="Appointments" value={appointments.length} note="Platform records" icon="▤" /></div><section className="dashboard-section"><div className="section-heading compact-heading"><div><span className="eyebrow">Platform activity</span><h2>Recent appointments</h2></div><Link className="text-link" to="/admin/appointments">View all →</Link></div><AdminAppointments compact /></section><section className="dashboard-section"><div className="section-heading compact-heading"><div><span className="eyebrow">Care network</span><h2>Doctor directory</h2></div><Link className="text-link" to="/admin/doctors">Manage doctors →</Link></div><AdminDoctors compact /></section></>
}

function AdminPatients() {
  return <><div className="dashboard-welcome"><div><span className="eyebrow">People in the platform</span><h1>Patient management</h1><p>Patient records are not exposed by the current admin API.</p></div></div><div className="empty-state"><h2>Patient listing unavailable</h2><p>The backend currently has no admin patient-list endpoint. No sample records are shown.</p></div></>
}

function AdminDoctorsPage() {
  const { refresh } = useApp()
  const specialtiesState = useRemote(() => clinicService.getSpecialties())
  const [message, setMessage] = useState('')
  const [saving, setSaving] = useState(false)
  const submit = async (event) => {
    event.preventDefault()
    setMessage('')
    setSaving(true)
    const formElement = event.currentTarget
    const form = new FormData(formElement)
    try {
      await clinicService.createDoctor({
        full_name: form.get('full_name'),
        email: form.get('email'),
        phone: form.get('phone') || null,
        password: form.get('password'),
        specialty_id: Number(form.get('specialty_id')),
        license_number: form.get('license_number'),
        qualifications: form.get('qualifications'),
        consultation_fee: form.get('consultation_fee'),
        bio: form.get('bio') || null,
      })
      formElement.reset()
      setMessage('Doctor account created.')
      refresh()
    } catch (failure) { setMessage(failure.message) } finally { setSaving(false) }
  }
  return <><div className="dashboard-welcome"><div><span className="eyebrow">Care network</span><h1>Doctor management</h1><p>Manage clinician accounts and directory status.</p></div></div><form className="settings-card" onSubmit={submit}><h2>Add a doctor</h2><div className="settings-fields"><FormField name="full_name" label="Full name" required /><FormField name="email" label="Email address" type="email" required /><FormField name="phone" label="Phone number" type="tel" /><FormField name="password" label="Temporary password (12+ characters)" type="password" minLength="12" required /><label className="form-field">Specialty<select name="specialty_id" required defaultValue="">{(specialtiesState.data || []).map((item) => <option key={item.id} value={item.id}>{item.name}</option>)}</select></label><FormField name="license_number" label="License number" required /><FormField name="qualifications" label="Qualifications" required /><FormField name="consultation_fee" label="Consultation fee" type="number" min="0" step="0.01" required /><label className="form-field">Biography<textarea name="bio" rows="3" /></label></div><ErrorNotice message={specialtiesState.error} onRetry={specialtiesState.reload} />{message && <p className="form-message" role="status">{message}</p>}<button className="button" disabled={saving || specialtiesState.loading}>{saving ? 'Creating…' : 'Create doctor account'}</button></form><div className="dashboard-section"><AdminDoctors /></div></>
}

function NotFound() {
  return <div className="container page-section not-found"><span className="eyebrow">That page isn't here</span><h1>Let's find a better way.</h1><Link className="button" to="/">Back to MediSlot</Link></div>
}

export default function App() {
  const [refreshVersion, setRefreshVersion] = useState(0)
  const [actionError, setActionError] = useState('')
  const refresh = () => setRefreshVersion((value) => value + 1)
  const runMutation = async (operation) => {
    setActionError('')
    try {
      await operation()
      refresh()
    } catch (failure) {
      setActionError(failure.message)
    }
  }
  const cancelAppointment = (id) => runMutation(() => clinicService.cancelAppointment(id))
  const updateAppointment = (id, status) => runMutation(() => clinicService.updateDoctorAppointment(id, status))
  const updateAdminAppointment = (id, status) => runMutation(() => clinicService.updateAdminAppointment(id, status))
  const updateDoctor = (id, body) => runMutation(() => clinicService.updateDoctor(id, body))
  const context = { cancelAppointment, updateAppointment, updateAdminAppointment, updateDoctor, refreshVersion, refresh }
  const dashboard = (role, children) => <ProtectedRoute role={role}><DashboardLayout role={role} actionError={actionError}>{children}</DashboardLayout></ProtectedRoute>
  return <AppContext.Provider value={context}><div className="app-shell"><Routes>
    <Route element={<PublicLayout />}><Route index element={<HomePage />} /><Route path="doctors" element={<DoctorsPage />} /><Route path="doctors/:id" element={<DoctorDetailsPage />} /><Route path="about" element={<AboutPage />} /><Route path="contact" element={<ContactPage />} /><Route path="login" element={<LoginPage />} /><Route path="register" element={<RegisterPage />} /><Route path="*" element={<NotFound />} /></Route>
    <Route path="patient" element={dashboard('patient', <Outlet />)}><Route index element={<PatientOverview />} /><Route path="doctors" element={<DoctorList patient />} /><Route path="appointments" element={<PatientAppointments />} /><Route path="history" element={<PatientAppointments history />} /><Route path="settings" element={<PatientSettings />} /></Route>
    <Route path="doctor" element={dashboard('doctor', <Outlet />)}><Route index element={<DoctorOverview />} /><Route path="appointments" element={<DoctorAppointments />} /><Route path="availability" element={<DoctorAvailability />} /><Route path="settings" element={<DoctorSettings />} /></Route>
    <Route path="admin" element={dashboard('admin', <Outlet />)}><Route index element={<AdminOverview />} /><Route path="doctors" element={<AdminDoctorsPage />} /><Route path="patients" element={<AdminPatients />} /><Route path="appointments" element={<AdminAppointments />} /></Route>
  </Routes></div></AppContext.Provider>
}
