import { useEffect, useState } from 'react';
import { Link, useLocation, useNavigate, useParams } from 'react-router-dom';
import { ArrowLeft, ArrowRight, BriefcaseBusiness, Mail, Pencil, Search, Trash2, UsersRound } from 'lucide-react';
import { deleteEmployee, getEmployees, getEmployee } from '../api';

const currency = new Intl.NumberFormat('en-US', { style: 'currency', currency: 'USD', maximumFractionDigits: 0 });

export default function DisplayEmployee() {
  const { id } = useParams();
  const navigate = useNavigate();
  const location = useLocation();
  const [employees, setEmployees] = useState([]);
  const [employee, setEmployee] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [search, setSearch] = useState('');
  const [department, setDepartment] = useState('all');
  const [notice, setNotice] = useState(location.state?.notice || '');
  const [deletingId, setDeletingId] = useState(null);

  useEffect(() => {
    let active = true;
    setLoading(true);
    setError('');
    const request = id ? getEmployee(id) : getEmployees();
    request.then((data) => {
      if (!active) return;
      if (id) setEmployee(data);
      else setEmployees(data);
    }).catch((requestError) => {
      if (active) setError(requestError.message);
    }).finally(() => {
      if (active) setLoading(false);
    });
    return () => { active = false; };
  }, [id]);

  async function handleDelete(target) {
    if (!window.confirm(`Delete ${target.first_name} ${target.last_name}? This cannot be undone.`)) return;
    setDeletingId(target.id);
    setError('');
    try {
      await deleteEmployee(target.id);
      if (id) navigate('/employees', { state: { notice: 'Employee deleted.' } });
      else {
        setEmployees((current) => current.filter((item) => item.id !== target.id));
        setNotice('Employee deleted.');
      }
    } catch (requestError) {
      setError(requestError.message);
    } finally {
      setDeletingId(null);
    }
  }

  const departments = [...new Set(employees.map((item) => item.department).filter(Boolean))].sort();
  const filteredEmployees = employees.filter((item) => {
    const searchText = `${item.first_name} ${item.last_name} ${item.email} ${item.position || ''}`.toLowerCase();
    return searchText.includes(search.toLowerCase()) && (department === 'all' || item.department === department);
  });

  if (loading) return <p>Loading...</p>;

  if (id && employee) {
    return (
      <div className="employee-detail-page">
        <Link to="/employees" className="back-link"><ArrowLeft size={16} /> Directory</Link>
        {notice && <div className="notice notice-success" role="status">{notice}</div>}
        {error && <div className="notice notice-error" role="alert">{error}</div>}
        <section className="profile-banner">
          <span className="profile-avatar">{employee.first_name?.[0]}{employee.last_name?.[0]}</span>
          <div className="profile-title"><p className="eyebrow">EMPLOYEE PROFILE / #{employee.id}</p><h1>{employee.first_name} {employee.last_name}</h1><p>{employee.position || 'No title assigned'}{employee.department ? ` · ${employee.department}` : ''}</p></div>
          <div className="profile-actions">
            <Link to={`/employees/${employee.id}/edit`} className="button button-secondary"><Pencil size={15} /> Edit</Link>
            <button type="button" className="button button-danger" onClick={() => handleDelete(employee)} disabled={deletingId === employee.id}><Trash2 size={15} /> Delete</button>
          </div>
        </section>
        <section className="detail-grid">
          <article className="detail-panel"><p className="eyebrow">CONTACT</p><div className="detail-value"><Mail size={17} /><div><small>Email address</small><a href={`mailto:${employee.email}`}>{employee.email}</a></div></div></article>
          <article className="detail-panel"><p className="eyebrow">ROLE</p><div className="detail-value"><BriefcaseBusiness size={17} /><div><small>Department</small><strong>{employee.department || 'Not assigned'}</strong></div></div><div className="detail-subvalue"><small>Position</small><strong>{employee.position || 'Not assigned'}</strong></div></article>
          <article className="detail-panel salary-panel"><p className="eyebrow">COMPENSATION</p><strong className="salary-value">{employee.salary == null ? 'Not listed' : currency.format(Number(employee.salary))}</strong><small>Annual salary</small></article>
        </section>
      </div>
    );
  }

  if (id) {
    return (
      <div className="employee-detail-page">
        <Link to="/employees" className="back-link"><ArrowLeft size={16} /> Directory</Link>
        <div className="notice notice-error" role="alert">{error || 'Employee not found.'}</div>
      </div>
    );
  }

  return (
    <div className="directory-page">
      <div className="page-heading">
        <div><p className="eyebrow">WORKSPACE / DIRECTORY</p><h1>Employee directory</h1><p className="page-subtitle">Search, review, and manage employee records.</p></div>
        <span className="directory-count"><strong>{employees.length}</strong> {employees.length === 1 ? 'employee' : 'employees'}</span>
      </div>
      {notice && <div className="notice notice-success" role="status">{notice}</div>}
      {error && <div className="notice notice-error" role="alert">{error}</div>}
      <section className="directory-panel">
        <div className="directory-toolbar">
          <label className="search-control"><Search size={17} /><span className="sr-only">Search employees</span><input value={search} onChange={(event) => setSearch(event.target.value)} placeholder="Search name, email, or role" /></label>
          <label className="filter-control"><span className="sr-only">Filter by department</span><select value={department} onChange={(event) => setDepartment(event.target.value)}><option value="all">All departments</option>{departments.map((item) => <option key={item} value={item}>{item}</option>)}</select></label>
        </div>
        {employees.length === 0 ? (
          <div className="empty-state"><UsersRound size={25} /><h3>No employee records yet</h3><p>Add an employee record to populate the directory.</p><Link to="/employees/new" className="button button-primary">Add employee</Link></div>
        ) : filteredEmployees.length === 0 ? (
          <div className="empty-state compact-empty"><Search size={22} /><h3>No matches found</h3><p>Try a different search or department.</p></div>
        ) : (
          <div className="table-scroll"><table className="employee-table"><thead><tr><th>EMPLOYEE</th><th>DEPARTMENT</th><th>POSITION</th><th>ANNUAL SALARY</th><th><span className="sr-only">Actions</span></th></tr></thead><tbody>
            {filteredEmployees.map((item) => (
              <tr key={item.id}>
                <td><Link to={`/employees/${item.id}`} className="table-employee"><span className="avatar">{item.first_name?.[0]}{item.last_name?.[0]}</span><span><strong>{item.first_name} {item.last_name}</strong><small>{item.email}</small></span></Link></td>
                <td><span className="department-label">{item.department || 'Unassigned'}</span></td>
                <td>{item.position || '—'}</td>
                <td>{item.salary == null ? '—' : currency.format(Number(item.salary))}</td>
                <td><div className="row-actions"><Link to={`/employees/${item.id}`} className="icon-button" aria-label={`View ${item.first_name} ${item.last_name}`} title="View employee"><ArrowRight size={17} /></Link><Link to={`/employees/${item.id}/edit`} className="icon-button" aria-label={`Edit ${item.first_name} ${item.last_name}`} title="Edit employee"><Pencil size={15} /></Link><button type="button" className="icon-button icon-danger" aria-label={`Delete ${item.first_name} ${item.last_name}`} title="Delete employee" disabled={deletingId === item.id} onClick={() => handleDelete(item)}><Trash2 size={15} /></button></div></td>
              </tr>
            ))}
          </tbody></table></div>
        )}
        <div className="directory-footer">Showing {filteredEmployees.length} of {employees.length} records <span><ArrowRight size={14} /> Employee data updates immediately</span></div>
      </section>
    </div>
  );
}
