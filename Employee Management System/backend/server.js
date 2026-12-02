const express = require('express');
const cors = require('cors');
const fs = require('node:fs');
const path = require('node:path');
require('dotenv').config();
const pool = require('./db');

const app = express();
app.use(cors({ origin: process.env.FRONTEND_ORIGIN || 'http://localhost:5173' }));
app.use(express.json());

const demoDataPath = path.join(__dirname, 'data', 'employees.json');
const seedEmployees = [
  { id: 1, first_name: 'John', last_name: 'Doe', email: 'john.doe@example.com', department: 'Engineering', position: 'Software Engineer', salary: 75000 },
  { id: 2, first_name: 'Jane', last_name: 'Smith', email: 'jane.smith@example.com', department: 'HR', position: 'HR Manager', salary: 68000 },
  { id: 3, first_name: 'Ravi', last_name: 'Kumar', email: 'ravi.kumar@example.com', department: 'Finance', position: 'Accountant', salary: 60000 },
];
let demoEmployees = seedEmployees;
let demoMode = false;

try {
  const savedEmployees = JSON.parse(fs.readFileSync(demoDataPath, 'utf8'));
  if (Array.isArray(savedEmployees)) demoEmployees = savedEmployees;
} catch (error) {
  if (error.code !== 'ENOENT') console.warn('Could not load local employee data:', error.message);
}

function saveDemoEmployees() {
  fs.mkdirSync(path.dirname(demoDataPath), { recursive: true });
  fs.writeFileSync(demoDataPath, JSON.stringify(demoEmployees, null, 2));
}

function enableDemoMode(error) {
  if (process.env.NODE_ENV === 'production' || error.code === 'ER_DUP_ENTRY') return false;
  if (!demoMode) console.warn('MySQL unavailable; switching to local employee storage:', error.message);
  demoMode = true;
  return true;
}

function normalizeEmployee(body) {
  const first_name = typeof body?.first_name === 'string' ? body.first_name.trim() : '';
  const last_name = typeof body?.last_name === 'string' ? body.last_name.trim() : '';
  const email = typeof body?.email === 'string' ? body.email.trim() : '';
  const department = typeof body?.department === 'string' ? body.department.trim() || null : null;
  const position = typeof body?.position === 'string' ? body.position.trim() || null : null;
  const salary = body?.salary === '' || body?.salary == null ? null : Number(body.salary);

  if (!first_name || !last_name || !email || !/^\S+@\S+\.\S+$/.test(email)) {
    return { error: 'First name, last name, and a valid email are required.' };
  }
  if (first_name.length > 50 || last_name.length > 50 || email.length > 100 || department?.length > 50 || position?.length > 50) {
    return { error: 'Employee fields exceed the maximum allowed length.' };
  }
  if (salary !== null && (!Number.isFinite(salary) || salary < 0)) {
    return { error: 'Salary must be a non-negative number.' };
  }
  if (salary !== null && salary > 99999999.99) {
    return { error: 'Salary exceeds the maximum allowed amount.' };
  }

  return {
    employee: {
      first_name,
      last_name,
      email,
      department,
      position,
      salary,
    },
  };
}

function createDemoEmployee(employee) {
  if (demoEmployees.some((item) => item.email.toLowerCase() === employee.email.toLowerCase())) {
    return { error: 'An employee with this email already exists.' };
  }
  const id = demoEmployees.reduce((maximum, item) => Math.max(maximum, item.id), 0) + 1;
  const created = { id, ...employee };
  demoEmployees.push(created);
  saveDemoEmployees();
  return { employee: created };
}

function updateDemoEmployee(id, employee) {
  const index = demoEmployees.findIndex((item) => item.id === id);
  if (index === -1) return { notFound: true };
  if (demoEmployees.some((item) => item.id !== id && item.email.toLowerCase() === employee.email.toLowerCase())) {
    return { error: 'An employee with this email already exists.' };
  }
  demoEmployees[index] = { id, ...employee };
  saveDemoEmployees();
  return { employee: demoEmployees[index] };
}

function sendDatabaseError(res, error) {
  if (error.code === 'ER_DUP_ENTRY') {
    return res.status(409).json({ message: 'An employee with this email already exists.' });
  }
  console.error(error);
  return res.status(500).json({ message: 'Database request failed. Check the MySQL connection and employee schema.' });
}

app.get('/api/employees', async (req, res) => {
  if (demoMode) return res.json(demoEmployees);
  try {
    const [rows] = await pool.query('SELECT * FROM employees ORDER BY id');
    res.json(rows);
  } catch (err) {
    if (enableDemoMode(err)) return res.json(demoEmployees);
    return sendDatabaseError(res, err);
  }
});

app.get('/api/employees/:id', async (req, res) => {
  const id = Number(req.params.id);
  if (!Number.isInteger(id) || id <= 0) {
    return res.status(400).json({ message: 'Invalid employee id' });
  }
  if (demoMode) {
    const employee = demoEmployees.find((item) => item.id === id);
    return employee ? res.json(employee) : res.status(404).json({ message: 'Employee not found' });
  }
  try {
    const [rows] = await pool.query('SELECT * FROM employees WHERE id = ?', [id]);
    if (rows.length === 0) {
      return res.status(404).json({ message: 'Employee not found' });
    }
    res.json(rows[0]);
  } catch (err) {
    if (enableDemoMode(err)) {
      const employee = demoEmployees.find((item) => item.id === id);
      return employee ? res.json(employee) : res.status(404).json({ message: 'Employee not found' });
    }
    return sendDatabaseError(res, err);
  }
});

app.post('/api/employees', async (req, res) => {
  const result = normalizeEmployee(req.body);
  if (result.error) return res.status(400).json({ message: result.error });
  const { employee } = result;

  if (demoMode) {
    const created = createDemoEmployee(employee);
    return created.error ? res.status(409).json({ message: created.error }) : res.status(201).json(created.employee);
  }
  try {
    const [insertResult] = await pool.query(
      'INSERT INTO employees (first_name, last_name, email, department, position, salary) VALUES (?, ?, ?, ?, ?, ?)',
      [employee.first_name, employee.last_name, employee.email, employee.department, employee.position, employee.salary]
    );
    res.status(201).json({ id: insertResult.insertId, ...employee });
  } catch (err) {
    if (enableDemoMode(err)) {
      const created = createDemoEmployee(employee);
      return created.error ? res.status(409).json({ message: created.error }) : res.status(201).json(created.employee);
    }
    return sendDatabaseError(res, err);
  }
});

app.put('/api/employees/:id', async (req, res) => {
  const id = Number(req.params.id);
  if (!Number.isInteger(id) || id <= 0) return res.status(400).json({ message: 'Invalid employee id' });
  const result = normalizeEmployee(req.body);
  if (result.error) return res.status(400).json({ message: result.error });
  const { employee } = result;

  if (demoMode) {
    const updated = updateDemoEmployee(id, employee);
    if (updated.notFound) return res.status(404).json({ message: 'Employee not found' });
    return updated.error ? res.status(409).json({ message: updated.error }) : res.json(updated.employee);
  }
  try {
    const [existing] = await pool.query('SELECT id FROM employees WHERE id = ?', [id]);
    if (existing.length === 0) return res.status(404).json({ message: 'Employee not found' });
    await pool.query(
      'UPDATE employees SET first_name = ?, last_name = ?, email = ?, department = ?, position = ?, salary = ? WHERE id = ?',
      [employee.first_name, employee.last_name, employee.email, employee.department, employee.position, employee.salary, id]
    );
    res.json({ id, ...employee });
  } catch (err) {
    if (enableDemoMode(err)) {
      const updated = updateDemoEmployee(id, employee);
      if (updated.notFound) return res.status(404).json({ message: 'Employee not found' });
      return updated.error ? res.status(409).json({ message: updated.error }) : res.json(updated.employee);
    }
    return sendDatabaseError(res, err);
  }
});

app.delete('/api/employees/:id', async (req, res) => {
  const id = Number(req.params.id);
  if (!Number.isInteger(id) || id <= 0) return res.status(400).json({ message: 'Invalid employee id' });

  if (demoMode) {
    const index = demoEmployees.findIndex((item) => item.id === id);
    if (index === -1) return res.status(404).json({ message: 'Employee not found' });
    demoEmployees.splice(index, 1);
    saveDemoEmployees();
    return res.status(204).end();
  }
  try {
    const [deleteResult] = await pool.query('DELETE FROM employees WHERE id = ?', [id]);
    if (deleteResult.affectedRows === 0) return res.status(404).json({ message: 'Employee not found' });
    res.status(204).end();
  } catch (err) {
    if (enableDemoMode(err)) {
      const index = demoEmployees.findIndex((item) => item.id === id);
      if (index === -1) return res.status(404).json({ message: 'Employee not found' });
      demoEmployees.splice(index, 1);
      saveDemoEmployees();
      return res.status(204).end();
    }
    return sendDatabaseError(res, err);
  }
});

const PORT = process.env.PORT || 5000;
app.listen(PORT, () => console.log(`Server running on http://localhost:${PORT}`));
