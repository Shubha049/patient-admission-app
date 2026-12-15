import { useCallback, useEffect, useState } from 'react'
import * as api from './api'
import PatientForm from './PatientForm'

const fmtDate = (s) => new Date(s + 'T00:00:00').toLocaleDateString('en-IN', { day: '2-digit', month: 'short', year: 'numeric' })

export default function App() {
  const [options, setOptions] = useState(null)
  const [patients, setPatients] = useState([])
  const [filters, setFilters] = useState({ search: '', ward: '', department: '', doctor: '' })
  const [debounced, setDebounced] = useState(filters)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [formFor, setFormFor] = useState(null) // null | 'new' | patient
  const [toDelete, setToDelete] = useState(null)
  const [toast, setToast] = useState('')

  useEffect(() => { api.getOptions().then(setOptions).catch((e) => setError(e.message)) }, [])

  useEffect(() => {
    const t = setTimeout(() => setDebounced(filters), 250)
    return () => clearTimeout(t)
  }, [filters])

  const load = useCallback(async () => {
    try {
      setPatients(await api.getPatients(debounced))
      setError('')
    } catch (e) {
      setError(e.message)
    } finally {
      setLoading(false)
    }
  }, [debounced])

  useEffect(() => { load() }, [load])

  useEffect(() => {
    if (!toast) return
    const t = setTimeout(() => setToast(''), 2500)
    return () => clearTimeout(t)
  }, [toast])

  const setFilter = (k) => (e) => setFilters({ ...filters, [k]: e.target.value })
  const hasFilters = Object.values(filters).some(Boolean)

  const save = async (data) => {
    if (formFor === 'new') await api.createPatient(data)
    else await api.updatePatient(formFor.id, data)
    setToast(formFor === 'new' ? 'Patient added' : 'Patient updated')
    setFormFor(null)
    load()
  }

  const discharge = async (p) => {
    try { await api.dischargePatient(p.id); setToast(`${p.name} discharged`); load() }
    catch (e) { setError(e.message) }
  }

  const confirmDelete = async () => {
    try { await api.deletePatient(toDelete.id); setToast('Patient deleted'); setToDelete(null); load() }
    catch (e) { setError(e.message); setToDelete(null) }
  }

  return (
    <div className="app">
      <header>
        <h1>Patient Admission Manager</h1>
        <button className="btn primary" disabled={!options} onClick={() => setFormFor('new')}>+ Add patient</button>
      </header>

      <section className="filters">
        <input type="search" placeholder="Search by name…" value={filters.search} onChange={setFilter('search')} aria-label="Search by name" />
        {options && [['ward', 'wards', 'Ward'], ['department', 'departments', 'Department'], ['doctor', 'doctors', 'Doctor']].map(([k, list, label]) => (
          <select key={k} value={filters[k]} onChange={setFilter(k)} aria-label={`Filter by ${label}`}>
            <option value="">All {label.toLowerCase()}s</option>
            {options[list].map((o) => <option key={o}>{o}</option>)}
          </select>
        ))}
        {hasFilters && <button className="btn" onClick={() => setFilters({ search: '', ward: '', department: '', doctor: '' })}>Clear</button>}
      </section>

      {error && <div className="banner">{error}</div>}

      {loading ? <p className="empty">Loading…</p> : patients.length === 0 ? (
        <p className="empty">{hasFilters ? 'No patients match your search/filters.' : 'No patients yet. Add the first one.'}</p>
      ) : (
        <>
          <div className="table-wrap">
            <table>
              <thead>
                <tr><th>Name</th><th>Age</th><th>Gender</th><th>Ward</th><th>Department</th><th>Doctor</th><th>Admitted</th><th>Status</th><th>Actions</th></tr>
              </thead>
              <tbody>
                {patients.map((p) => (
                  <tr key={p.id}>
                    <td data-label="Name"><strong>{p.name}</strong></td>
                    <td data-label="Age">{p.age}</td>
                    <td data-label="Gender">{p.gender}</td>
                    <td data-label="Ward">{p.ward}</td>
                    <td data-label="Department">{p.department}</td>
                    <td data-label="Doctor">{p.doctor}</td>
                    <td data-label="Admitted">{fmtDate(p.admission_date)}</td>
                    <td data-label="Status"><span className={`badge ${p.status.toLowerCase()}`}>{p.status}</span></td>
                    <td className="row-actions">
                      <button className="btn sm" onClick={() => setFormFor(p)}>Edit</button>
                      {p.status === 'Admitted' && <button className="btn sm ok" onClick={() => discharge(p)}>Discharge</button>}
                      <button className="btn sm danger" onClick={() => setToDelete(p)}>Delete</button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <p className="count">{patients.length} patient{patients.length !== 1 && 's'}</p>
        </>
      )}

      {formFor && options && (
        <PatientForm options={options} patient={formFor === 'new' ? null : formFor} onSubmit={save} onCancel={() => setFormFor(null)} />
      )}

      {toDelete && (
        <div className="modal-backdrop" onClick={() => setToDelete(null)}>
          <div className="modal small" role="alertdialog" onClick={(e) => e.stopPropagation()}>
            <h2>Delete patient?</h2>
            <p>This will permanently remove <strong>{toDelete.name}</strong>. This cannot be undone.</p>
            <div className="actions">
              <button className="btn" onClick={() => setToDelete(null)}>Cancel</button>
              <button className="btn danger solid" onClick={confirmDelete}>Delete</button>
            </div>
          </div>
        </div>
      )}

      {toast && <div className="toast">{toast}</div>}
    </div>
  )
}
