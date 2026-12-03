import { useCallback, useEffect, useState } from "react";
import { api } from "./api";

function Alert({ message, type }) {
  if (!message) return null;
  return <div className={`alert ${type}`}>{message}</div>;
}

function DepartmentForm({ onCreated }) {
  const [form, setForm] = useState({ name: "", location: "" });
  const [error, setError] = useState("");

  const submit = async (e) => {
    e.preventDefault();
    setError("");
    try {
      await api.createDepartment(form);
      setForm({ name: "", location: "" });
      onCreated("Department created");
    } catch (err) {
      setError(err.message);
    }
  };

  return (
    <form className="card" onSubmit={submit}>
      <h3>Add Department</h3>
      <input
        placeholder="Name"
        value={form.name}
        onChange={(e) => setForm({ ...form, name: e.target.value })}
        required
      />
      <input
        placeholder="Location"
        value={form.location}
        onChange={(e) => setForm({ ...form, location: e.target.value })}
        required
      />
      <button type="submit">Create</button>
      <Alert message={error} type="error" />
    </form>
  );
}

function EmployeeForm({ departments, onCreated }) {
  const [form, setForm] = useState({ name: "", email: "", department_id: "" });
  const [error, setError] = useState("");

  const submit = async (e) => {
    e.preventDefault();
    setError("");
    try {
      await api.createEmployee({ ...form, department_id: Number(form.department_id) });
      setForm({ name: "", email: "", department_id: "" });
      onCreated("Employee created");
    } catch (err) {
      setError(err.message);
    }
  };

  return (
    <form className="card" onSubmit={submit}>
      <h3>Add Employee</h3>
      <input
        placeholder="Name"
        value={form.name}
        onChange={(e) => setForm({ ...form, name: e.target.value })}
        required
      />
      <input
        type="email"
        placeholder="Email"
        value={form.email}
        onChange={(e) => setForm({ ...form, email: e.target.value })}
        required
      />
      <select
        value={form.department_id}
        onChange={(e) => setForm({ ...form, department_id: e.target.value })}
        required
      >
        <option value="">Select department</option>
        {departments.map((d) => (
          <option key={d.id} value={d.id}>
            {d.name} ({d.location})
          </option>
        ))}
      </select>
      <button type="submit">Create</button>
      <Alert message={error} type="error" />
    </form>
  );
}

function EmployeeLookup() {
  const [id, setId] = useState("");
  const [employee, setEmployee] = useState(null);
  const [error, setError] = useState("");

  const lookup = async (e) => {
    e.preventDefault();
    setError("");
    setEmployee(null);
    try {
      setEmployee(await api.getEmployee(id));
    } catch (err) {
      setError(err.message);
    }
  };

  return (
    <form className="card" onSubmit={lookup}>
      <h3>Find Employee by ID</h3>
      <input type="number" min="1" placeholder="Employee ID" value={id} onChange={(e) => setId(e.target.value)} required />
      <button type="submit">Search</button>
      <Alert message={error} type="error" />
      {employee && (
        <div className="result">
          <strong>{employee.name}</strong> &lt;{employee.email}&gt;
          <br />
          {employee.department.name} — {employee.department.location}
        </div>
      )}
    </form>
  );
}

export default function App() {
  const [departments, setDepartments] = useState([]);
  const [employees, setEmployees] = useState([]);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [loading, setLoading] = useState(true);

  const load = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const [depts, emps] = await Promise.all([api.getDepartments(), api.getEmployees()]);
      setDepartments(depts);
      setEmployees(emps);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  const handleCreated = (msg) => {
    setNotice(msg);
    setTimeout(() => setNotice(""), 2500);
    load();
  };

  return (
    <div className="container">
      <header>
        <h1>Employee & Department Portal</h1>
        <p className="subtitle">React → API Gateway (:8000) → Employee / Department services</p>
        <button className="secondary" onClick={load}>Refresh</button>
      </header>

      <Alert message={error} type="error" />
      <Alert message={notice} type="success" />

      <section className="forms">
        <DepartmentForm onCreated={handleCreated} />
        <EmployeeForm departments={departments} onCreated={handleCreated} />
        <EmployeeLookup />
      </section>

      {loading ? (
        <p>Loading…</p>
      ) : (
        <section className="tables">
          <div className="card">
            <h3>Departments ({departments.length})</h3>
            <table>
              <thead>
                <tr><th>ID</th><th>Name</th><th>Location</th></tr>
              </thead>
              <tbody>
                {departments.map((d) => (
                  <tr key={d.id}><td>{d.id}</td><td>{d.name}</td><td>{d.location}</td></tr>
                ))}
              </tbody>
            </table>
          </div>

          <div className="card">
            <h3>Employees ({employees.length})</h3>
            <table>
              <thead>
                <tr><th>ID</th><th>Name</th><th>Email</th><th>Department</th></tr>
              </thead>
              <tbody>
                {employees.length === 0 ? (
                  <tr><td colSpan="4" className="empty">No employees yet</td></tr>
                ) : (
                  employees.map((e) => (
                    <tr key={e.id}>
                      <td>{e.id}</td><td>{e.name}</td><td>{e.email}</td>
                      <td>{e.department.name}</td>
                    </tr>
                  ))
                )}
              </tbody>
            </table>
          </div>
        </section>
      )}
    </div>
  );
}
