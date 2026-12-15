import { useState } from 'react'
import { todayStr, validate } from './validation'

const EMPTY = { name: '', age: '', gender: '', ward: '', department: '', doctor: '', admission_date: todayStr(), status: 'Admitted' }

function Field({ label, error, children }) {
  return (
    <label className="field">
      <span>{label}</span>
      {children}
      {error && <small className="error" role="alert">{error}</small>}
    </label>
  )
}

export default function PatientForm({ options, patient, onSubmit, onCancel }) {
  const [form, setForm] = useState(patient ? { ...patient } : EMPTY)
  const [errors, setErrors] = useState({})
  const [serverError, setServerError] = useState('')
  const [saving, setSaving] = useState(false)

  const set = (k) => (e) => setForm({ ...form, [k]: e.target.value })

  const submit = async (e) => {
    e.preventDefault()
    setServerError('')
    const errs = validate(form)
    setErrors(errs)
    if (Object.keys(errs).length) return
    setSaving(true)
    try {
      await onSubmit({ ...form, name: form.name.trim(), age: Number(form.age) })
    } catch (err) {
      setErrors(err.errors || {})
      setServerError(err.message)
      setSaving(false)
    }
  }

  const select = (k, list, label) => (
    <Field label={label} error={errors[k]}>
      <select value={form[k]} onChange={set(k)} className={errors[k] ? 'invalid' : ''}>
        <option value="">Select {label.toLowerCase()}</option>
        {list.map((o) => <option key={o}>{o}</option>)}
      </select>
    </Field>
  )

  return (
    <div className="modal-backdrop" onClick={onCancel}>
      <form className="modal" onClick={(e) => e.stopPropagation()} onSubmit={submit} noValidate>
        <h2>{patient ? 'Edit patient' : 'Add patient'}</h2>
        {serverError && <div className="banner">{serverError}</div>}
        <div className="grid">
          <Field label="Name" error={errors.name}>
            <input value={form.name} onChange={set('name')} placeholder="Full name" className={errors.name ? 'invalid' : ''} />
          </Field>
          <Field label="Age" error={errors.age}>
            <input type="number" min="0" max="120" value={form.age} onChange={set('age')} placeholder="0 – 120" className={errors.age ? 'invalid' : ''} />
          </Field>
          {select('gender', options.genders, 'Gender')}
          {select('ward', options.wards, 'Ward')}
          {select('department', options.departments, 'Department')}
          {select('doctor', options.doctors, 'Doctor')}
          <Field label="Admission date" error={errors.admission_date}>
            <input type="date" max={todayStr()} value={form.admission_date} onChange={set('admission_date')} className={errors.admission_date ? 'invalid' : ''} />
          </Field>
          <Field label="Status" error={errors.status}>
            <select value={form.status} onChange={set('status')}>
              {options.statuses.map((s) => <option key={s}>{s}</option>)}
            </select>
          </Field>
        </div>
        <div className="actions">
          <button type="button" className="btn" onClick={onCancel}>Cancel</button>
          <button type="submit" className="btn primary" disabled={saving}>{saving ? 'Saving…' : 'Save'}</button>
        </div>
      </form>
    </div>
  )
}
