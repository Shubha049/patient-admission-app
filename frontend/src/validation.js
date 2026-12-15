export const todayStr = () => {
  const d = new Date()
  const p = (n) => String(n).padStart(2, '0')
  return `${d.getFullYear()}-${p(d.getMonth() + 1)}-${p(d.getDate())}`
}

const NAME_RE = /^[A-Za-z]+(?:[ .'-]+[A-Za-z]+)*\.?$/

export function validate(f) {
  const e = {}
  const name = (f.name || '').trim()
  if (!name) e.name = 'Name is required.'
  else if (!NAME_RE.test(name)) e.name = 'Name must contain letters only.'

  const age = String(f.age ?? '').trim()
  if (!age) e.age = 'Age is required.'
  else if (!/^\d+$/.test(age)) e.age = 'Age must be a whole number.'
  else if (Number(age) < 0 || Number(age) > 120) e.age = 'Age must be between 0 and 120.'

  ;[['gender', 'Gender'], ['ward', 'Ward'], ['department', 'Department'], ['doctor', 'Doctor']].forEach(
    ([k, label]) => { if (!f[k]) e[k] = `${label} is required.` },
  )

  if (!f.admission_date) e.admission_date = 'Admission date is required.'
  else if (f.admission_date > todayStr()) e.admission_date = 'Admission date cannot be in the future.'
  return e
}
