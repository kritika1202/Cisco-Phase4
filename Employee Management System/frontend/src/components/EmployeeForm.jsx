import { useEffect, useState } from 'react';
import { Link, useNavigate, useParams } from 'react-router-dom';
import { ArrowLeft, Save } from 'lucide-react';
import { createEmployee, getEmployee, updateEmployee } from '../api';

const emptyEmployee = {
  first_name: '',
  last_name: '',
  email: '',
  department: '',
  position: '',
  salary: '',
};

export default function EmployeeForm() {
  const { id } = useParams();
  const navigate = useNavigate();
  const [form, setForm] = useState(emptyEmployee);
  const [loading, setLoading] = useState(Boolean(id));
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState('');

  useEffect(() => {
    if (!id) return;
    let active = true;
    getEmployee(id).then((employee) => {
      if (!active) return;
      setForm({ ...emptyEmployee, ...employee, salary: employee.salary ?? '' });
    }).catch((requestError) => {
      if (active) setError(requestError.message);
    }).finally(() => {
      if (active) setLoading(false);
    });
    return () => { active = false; };
  }, [id]);

  function updateField(event) {
    const { name, value } = event.target;
    setForm((current) => ({ ...current, [name]: value }));
  }

  async function handleSubmit(event) {
    event.preventDefault();
    setSaving(true);
    setError('');
    const payload = { ...form, salary: form.salary === '' ? null : Number(form.salary) };
    try {
      const saved = id ? await updateEmployee(id, payload) : await createEmployee(payload);
      navigate(`/employees/${saved.id}`, { state: { notice: id ? 'Employee updated.' : 'Employee added.' } });
    } catch (requestError) {
      setError(requestError.message);
    } finally {
      setSaving(false);
    }
  }

  if (loading) return <p className="loading-state">Loading employee record...</p>;

  return (
    <div className="form-page">
      <Link to={id ? `/employees/${id}` : '/employees'} className="back-link"><ArrowLeft size={16} /> {id ? 'Employee profile' : 'Directory'}</Link>
      <div className="page-heading form-heading">
        <div><p className="eyebrow">WORKSPACE / {id ? 'EDIT EMPLOYEE' : 'NEW EMPLOYEE'}</p><h1>{id ? 'Update employee' : 'Add an employee'}</h1><p className="page-subtitle">{id ? 'Keep this employee record accurate and up to date.' : 'Create a new record in the employee directory.'}</p></div>
      </div>
      {error && <div className="notice notice-error" role="alert">{error}</div>}
      <form className="employee-form" onSubmit={handleSubmit}>
        <section className="form-section">
          <div className="form-section-heading"><span>01</span><div><h2>Personal details</h2><p>Basic contact information for this employee.</p></div></div>
          <div className="form-grid">
            <label className="field"><span>First name <b>*</b></span><input name="first_name" autoComplete="given-name" value={form.first_name} onChange={updateField} required maxLength={50} /></label>
            <label className="field"><span>Last name <b>*</b></span><input name="last_name" autoComplete="family-name" value={form.last_name} onChange={updateField} required maxLength={50} /></label>
            <label className="field field-wide"><span>Email address <b>*</b></span><input type="email" name="email" autoComplete="email" value={form.email} onChange={updateField} required maxLength={100} /></label>
          </div>
        </section>
        <section className="form-section">
          <div className="form-section-heading"><span>02</span><div><h2>Work details</h2><p>Department, role, and compensation.</p></div></div>
          <div className="form-grid">
            <label className="field"><span>Department</span><input name="department" value={form.department || ''} onChange={updateField} maxLength={50} placeholder="e.g. Engineering" /></label>
            <label className="field"><span>Position</span><input name="position" value={form.position || ''} onChange={updateField} maxLength={50} placeholder="e.g. Product Designer" /></label>
            <label className="field"><span>Annual salary</span><div className="input-prefix"><span>$</span><input type="number" name="salary" value={form.salary} onChange={updateField} min="0" step="0.01" placeholder="0.00" /></div></label>
          </div>
        </section>
        <div className="form-actions"><Link to={id ? `/employees/${id}` : '/employees'} className="button button-secondary">Cancel</Link><button type="submit" className="button button-primary" disabled={saving}>{saving ? 'Saving...' : <><Save size={16} /> {id ? 'Save changes' : 'Create employee'}</>}</button></div>
      </form>
    </div>
  );
}