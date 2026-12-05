export const specialties = [
  { name: 'Cardiology', icon: '♡', doctors: 12 },
  { name: 'Dermatology', icon: '✳', doctors: 8 },
  { name: 'Pediatrics', icon: '⌂', doctors: 10 },
  { name: 'Neurology', icon: '◉', doctors: 6 },
  { name: 'Orthopedics', icon: '⌁', doctors: 9 },
  { name: 'Ophthalmology', icon: '◎', doctors: 7 },
]

export const doctors = [
  {
    id: 'dr-olivia', name: 'Dr. Olivia Bennett', specialty: 'Cardiology',
    credentials: 'MD, FACC', experience: '12 years experience', rating: '4.98', reviews: 124,
    fee: 85, location: 'Westlake Medical Center',
    image: 'https://images.unsplash.com/photo-1559839734-2b71ea197ec2?auto=format&fit=crop&w=720&q=82',
    bio: 'Dr. Bennett takes a thoughtful, prevention-first approach to heart health. She works with patients to make care plans that feel practical, personal, and sustainable.',
    education: ['MD, Johns Hopkins University', 'Cardiology Fellowship, UCSF'],
    slots: ['09:00 AM', '10:30 AM', '01:00 PM', '03:30 PM'],
  },
  {
    id: 'dr-james', name: 'Dr. James Wilson', specialty: 'Dermatology',
    credentials: 'MD, FAAD', experience: '9 years experience', rating: '4.95', reviews: 98,
    fee: 75, location: 'Greenwood Skin Clinic',
    image: 'https://images.unsplash.com/photo-1612349317150-e413f6a5b16d?auto=format&fit=crop&w=720&q=82',
    bio: 'Dr. Wilson is a board-certified dermatologist focused on compassionate, evidence-based care for skin health at every stage of life.',
    education: ['MD, University of Michigan', 'Dermatology Residency, NYU'],
    slots: ['09:30 AM', '11:00 AM', '02:00 PM', '04:00 PM'],
  },
  {
    id: 'dr-amara', name: 'Dr. Amara Okafor', specialty: 'Pediatrics',
    credentials: 'MD, FAAP', experience: '14 years experience', rating: '4.99', reviews: 156,
    fee: 65, location: 'Little Fern Pediatrics',
    image: 'https://images.unsplash.com/photo-1594824476967-48c8b964273f?auto=format&fit=crop&w=720&q=82',
    bio: 'Dr. Okafor partners with families to help children feel comfortable, understood, and supported through every milestone.',
    education: ['MD, Emory University', 'Pediatrics Residency, Seattle Children’s'],
    slots: ['08:30 AM', '10:00 AM', '01:30 PM', '03:00 PM'],
  },
  {
    id: 'dr-ethan', name: 'Dr. Ethan Chen', specialty: 'Neurology',
    credentials: 'MD, FAAN', experience: '11 years experience', rating: '4.96', reviews: 87,
    fee: 95, location: 'North Shore Neurology',
    image: 'https://images.unsplash.com/photo-1622253692010-333f2da6031d?auto=format&fit=crop&w=720&q=82',
    bio: 'Dr. Chen helps people navigate neurological conditions with clear communication and a focus on improving everyday quality of life.',
    education: ['MD, Stanford University', 'Neurology Residency, Mass General'],
    slots: ['09:00 AM', '11:30 AM', '02:30 PM', '04:00 PM'],
  },
  {
    id: 'dr-sofia', name: 'Dr. Sofia Rivera', specialty: 'Orthopedics',
    credentials: 'MD, FAAOS', experience: '10 years experience', rating: '4.93', reviews: 76,
    fee: 90, location: 'Cedar Orthopedic Group',
    image: 'https://images.unsplash.com/photo-1551601651-2a8555f1a136?auto=format&fit=crop&w=720&q=82',
    bio: 'Dr. Rivera specializes in helping people return to the activities they love through collaborative, patient-centered orthopedic care.',
    education: ['MD, University of Texas', 'Orthopedic Surgery, UCLA Health'],
    slots: ['08:30 AM', '10:30 AM', '01:00 PM', '03:00 PM'],
  },
  {
    id: 'dr-noah', name: 'Dr. Noah Patel', specialty: 'Ophthalmology',
    credentials: 'MD, FACS', experience: '8 years experience', rating: '4.97', reviews: 63,
    fee: 80, location: 'Clearview Eye Care',
    image: 'https://images.unsplash.com/photo-1537368910025-700350fe46c7?auto=format&fit=crop&w=720&q=82',
    bio: 'Dr. Patel provides comprehensive eye care with a special interest in helping patients protect their vision for the long term.',
    education: ['MD, Boston University', 'Ophthalmology Residency, Wills Eye Hospital'],
    slots: ['09:00 AM', '10:00 AM', '01:30 PM', '04:00 PM'],
  },
]

const dateInDays = (days) => {
  const date = new Date()
  date.setDate(date.getDate() + days)
  return date.toISOString().slice(0, 10)
}

export const initialAppointments = [
  { id: 'apt-1001', doctorId: 'dr-olivia', patient: 'Alex Morgan', date: dateInDays(2), time: '10:30 AM', status: 'Confirmed', reason: 'Annual heart health check', fee: 85 },
  { id: 'apt-1002', doctorId: 'dr-amara', patient: 'Taylor Reed', date: dateInDays(4), time: '01:30 PM', status: 'Confirmed', reason: 'Routine check-up', fee: 65 },
  { id: 'apt-1003', doctorId: 'dr-james', patient: 'Alex Morgan', date: dateInDays(-18), time: '09:30 AM', status: 'Completed', reason: 'Skin consultation', fee: 75 },
]

export const patients = [
  { id: 'pt-01', name: 'Alex Morgan', email: 'alex.morgan@example.com', visits: 4, joined: 'Mar 2025' },
  { id: 'pt-02', name: 'Taylor Reed', email: 'taylor.reed@example.com', visits: 2, joined: 'Jun 2025' },
  { id: 'pt-03', name: 'Jordan Lee', email: 'jordan.lee@example.com', visits: 6, joined: 'Jan 2025' },
  { id: 'pt-04', name: 'Casey Brooks', email: 'casey.brooks@example.com', visits: 1, joined: 'Oct 2025' },
]

export const formatDate = (date) => new Date(`${date}T12:00:00`).toLocaleDateString('en-US', {
  weekday: 'short', month: 'short', day: 'numeric',
})
