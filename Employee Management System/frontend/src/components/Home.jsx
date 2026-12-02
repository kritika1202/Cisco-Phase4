import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { ArrowRight, Building2, CircleDollarSign, UsersRound } from 'lucide-react';
import { getEmployees } from '../api';

const currency = new Intl.NumberFormat('en-US', { style: 'currency', currency: 'USD', maximumFractionDigits: 0 });

export default function Home() {
  const [employees, setEmployees] = useState([]);
  const [error, setError] = useState('');

  useEffect(() => {
    getEmployees().then(setEmployees).catch((requestError) => setError(requestError.message));
  }, []);

  const departments = new Set(employees.map((employee) => employee.department).filter(Boolean));
  const salaries = employees.map((employee) => Number(employee.salary)).filter(Number.isFinite);
  const averageSalary = salaries.length ? salaries.reduce((total, salary) => total + salary, 0) / salaries.length : 0;
  const recentEmployees = [...employees].sort((first, second) => second.id - first.id).slice(0, 4);

  return (
    <div className="overview-page">
      <div className="page-heading">
        <div>
          <p className="eyebrow">WORKSPACE / OVERVIEW</p>
          <h1>People, at a glance.</h1>
          <p className="page-subtitle">A clear view of your team and employee records.</p>
        </div>
        <Link to="/employees" className="text-link">View directory <ArrowRight size={16} /></Link>
      </div>

      {error && <div className="notice notice-error" role="alert">{error}</div>}

      <section className="metric-grid" aria-label="Employee statistics">
        <article className="metric-panel metric-green">
          <div className="metric-top"><span>Total employees</span><UsersRound size={18} /></div>
          <strong>{employees.length}</strong>
          <small>Employee records</small>
        </article>
        <article className="metric-panel metric-coral">
          <div className="metric-top"><span>Departments</span><Building2 size={18} /></div>
          <strong>{departments.size}</strong>
          <small>Across the organization</small>
        </article>
        <article className="metric-panel metric-blue">
          <div className="metric-top"><span>Average salary</span><CircleDollarSign size={18} /></div>
          <strong>{currency.format(averageSalary)}</strong>
          <small>Annual, based on listed records</small>
        </article>
      </section>

      <section className="section-block">
        <div className="section-heading">
          <div><p className="eyebrow">TEAM DIRECTORY</p><h2>Recently added</h2></div>
          <Link to="/employees" className="text-link">All employees <ArrowRight size={16} /></Link>
        </div>
        {error ? null : recentEmployees.length === 0 ? (
          <div className="empty-state"><UsersRound size={25} /><h3>No employee records yet</h3><p>Add your first employee to get started.</p><Link to="/employees/new" className="button button-primary">Add employee</Link></div>
        ) : (
          <div className="recent-list">
            {recentEmployees.map((employee) => (
              <Link to={`/employees/${employee.id}`} className="recent-row" key={employee.id}>
                <span className="avatar">{employee.first_name?.[0]}{employee.last_name?.[0]}</span>
                <span className="recent-name"><strong>{employee.first_name} {employee.last_name}</strong><small>{employee.position || 'No title assigned'}</small></span>
                <span className="recent-department">{employee.department || 'Unassigned'}</span>
                <ArrowRight className="recent-arrow" size={17} />
              </Link>
            ))}
          </div>
        )}
      </section>
    </div>
  );
}
