import axios from 'axios';

const api = axios.create({
  baseURL: import.meta.env.VITE_API_URL || 'http://localhost:5000/api',
  timeout: 10000,
});

async function request(config, fallbackMessage) {
  try {
    const response = await api.request(config);
    return response.data;
  } catch (error) {
    const message = error.response?.data?.message
      || (error.code === 'ERR_NETWORK' ? 'Could not reach the employee service.' : fallbackMessage);
    throw new Error(message);
  }
}

export function getEmployees() {
  return request({ method: 'GET', url: '/employees' }, 'Failed to load employees.');
}

export function getEmployee(id) {
  return request({ method: 'GET', url: `/employees/${encodeURIComponent(id)}` }, 'Failed to load employee.');
}

export function createEmployee(employee) {
  return request({ method: 'POST', url: '/employees', data: employee }, 'Failed to create employee.');
}

export function updateEmployee(id, employee) {
  return request({ method: 'PUT', url: `/employees/${encodeURIComponent(id)}`, data: employee }, 'Failed to update employee.');
}

export function deleteEmployee(id) {
  return request({ method: 'DELETE', url: `/employees/${encodeURIComponent(id)}` }, 'Failed to delete employee.');
}
