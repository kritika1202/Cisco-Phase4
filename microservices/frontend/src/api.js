// All calls go through the API Gateway; the frontend never talks to a service directly.
const GATEWAY_URL = import.meta.env.VITE_GATEWAY_URL ?? "http://localhost:8000";

async function request(path, options = {}) {
  const res = await fetch(`${GATEWAY_URL}${path}`, {
    headers: { "Content-Type": "application/json" },
    ...options,
  });
  const data = await res.json().catch(() => null);
  if (!res.ok) {
    const detail = data?.detail;
    const message = Array.isArray(detail)
      ? detail.map((d) => `${d.loc?.at(-1)}: ${d.msg}`).join(", ")
      : detail ?? `Request failed (${res.status})`;
    throw new Error(message);
  }
  return data;
}

export const api = {
  getDepartments: () => request("/departments"),
  createDepartment: (dept) =>
    request("/departments", { method: "POST", body: JSON.stringify(dept) }),
  getEmployees: () => request("/employees"),
  getEmployee: (id) => request(`/employees/${id}`),
  createEmployee: (emp) =>
    request("/employees", { method: "POST", body: JSON.stringify(emp) }),
};
