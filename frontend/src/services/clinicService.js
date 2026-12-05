import { apiRequest } from './api'

const portraitImages = [
  'https://images.unsplash.com/photo-1559839734-2b71ea197ec2?auto=format&fit=crop&w=720&q=82',
  'https://images.unsplash.com/photo-1612349317150-e413f6a5b16d?auto=format&fit=crop&w=720&q=82',
  'https://images.unsplash.com/photo-1594824476967-48c8b964273f?auto=format&fit=crop&w=720&q=82',
  'https://images.unsplash.com/photo-1622253692010-333f2da6031d?auto=format&fit=crop&w=720&q=82',
  'https://images.unsplash.com/photo-1551601651-2a8555f1a136?auto=format&fit=crop&w=720&q=82',
  'https://images.unsplash.com/photo-1537368910025-700350fe46c7?auto=format&fit=crop&w=720&q=82',
]

const mapDoctor = (doctor) => ({
  ...doctor,
  name: doctor.full_name,
  specialty: doctor.specialty_name,
  credentials: doctor.qualifications,
  experience: '',
  fee: Number(doctor.consultation_fee),
  location: 'MediSlot care network',
  image: portraitImages[(doctor.id - 1) % portraitImages.length],
  education: [doctor.qualifications],
})

const mapAppointment = (appointment) => {
  const startsAt = new Date(appointment.starts_at)
  return {
    ...appointment,
    doctorId: appointment.doctor_id,
    doctor: appointment.doctor_name,
    image: portraitImages[(appointment.doctor_id - 1) % portraitImages.length],
    patient: appointment.patient_name,
    date: appointment.starts_at.slice(0, 10),
    time: startsAt.toLocaleTimeString([], { hour: 'numeric', minute: '2-digit', timeZone: 'UTC' }),
    status: appointment.status[0].toUpperCase() + appointment.status.slice(1),
    fee: Number(appointment.consultation_fee),
  }
}

export const clinicService = {
  async getSpecialties() {
    return apiRequest('/api/specialties', { auth: false })
  },
  async getDoctors({ specialty, search } = {}) {
    const params = new URLSearchParams({ limit: '100' })
    if (specialty) params.set('specialty', specialty)
    const doctors = (await apiRequest(`/api/doctors?${params}`, { auth: false })).map(mapDoctor)
    return search
      ? doctors.filter((doctor) => `${doctor.name} ${doctor.specialty} ${doctor.qualifications}`.toLowerCase().includes(search.toLowerCase()))
      : doctors
  },
  async getDoctor(id) {
    return mapDoctor(await apiRequest(`/api/doctors/${id}`, { auth: false }))
  },
  async getSlots(doctorId, date) {
    return apiRequest(`/api/doctors/${doctorId}/availability?date=${encodeURIComponent(date)}`, { auth: false })
  },
  async bookAppointment(doctorId, startsAt, reason) {
    return mapAppointment(await apiRequest('/api/appointments', {
      method: 'POST',
      body: { doctor_id: Number(doctorId), starts_at: startsAt, reason },
    }))
  },
  async getPatientAppointments() {
    return (await apiRequest('/api/patient/appointments')).map(mapAppointment)
  },
  async cancelAppointment(id) {
    return mapAppointment(await apiRequest(`/api/patient/appointments/${id}/cancel`, { method: 'POST' }))
  },
  async getDoctorAppointments() {
    return (await apiRequest('/api/doctor/appointments')).map(mapAppointment)
  },
  async updateDoctorAppointment(id, status) {
    return mapAppointment(await apiRequest(`/api/doctor/appointments/${id}/status`, {
      method: 'PATCH',
      body: { status: status.toLowerCase() },
    }))
  },
  async getDoctorAvailability() {
    return apiRequest('/api/doctor/availability')
  },
  async createAvailability(data) {
    return apiRequest('/api/doctor/availability', { method: 'POST', body: data })
  },
  async updateAvailability(id, data) {
    return apiRequest(`/api/doctor/availability/${id}`, { method: 'PUT', body: data })
  },
  async deleteAvailability(id) {
    return apiRequest(`/api/doctor/availability/${id}`, { method: 'DELETE' })
  },
  async getAdminDoctors() {
    return (await apiRequest('/api/admin/doctors')).map(mapDoctor)
  },
  async createDoctor(data) {
    return mapDoctor(await apiRequest('/api/admin/doctors', { method: 'POST', body: data }))
  },
  async updateDoctor(id, data) {
    return mapDoctor(await apiRequest(`/api/admin/doctors/${id}`, { method: 'PATCH', body: data }))
  },
  async getAdminAppointments() {
    return (await apiRequest('/api/admin/appointments')).map(mapAppointment)
  },
  async updateAdminAppointment(id, status) {
    return mapAppointment(await apiRequest(`/api/admin/appointments/${id}/status`, {
      method: 'PATCH',
      body: { status: status.toLowerCase() },
    }))
  },
}
