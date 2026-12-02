const tableBody = document.querySelector("#employee-table-body");
const employeeForm = document.querySelector("#employee-form");
const refreshButton = document.querySelector("#refresh-button");
const employeeCount = document.querySelector("#employee-count");
const averageSalary = document.querySelector("#average-salary");
const status = document.querySelector("#status");

function setStatus(message = "", isError = false) {
  status.textContent = message;
  status.className = `status${message ? " visible" : ""}${isError ? " error" : ""}`;
}

function formatSalary(value) {
  return new Intl.NumberFormat("en-US", {
    style: "currency",
    currency: "USD",
    maximumFractionDigits: 0,
  }).format(value);
}

async function loadEmployees() {
  refreshButton.disabled = true;
  setStatus("Loading employees...");

  try {
    const response = await fetch("/employees/");
    if (!response.ok) throw new Error("Could not load employees");

    const employees = await response.json();
    renderEmployees(employees);
    setStatus(employees.length ? "" : "No employees have been added yet.");
  } catch (error) {
    setStatus(error.message, true);
  } finally {
    refreshButton.disabled = false;
  }
}

function renderEmployees(employees) {
  tableBody.replaceChildren();

  employeeCount.textContent = `${employees.length} employee${employees.length === 1 ? "" : "s"}`;

  const average = employees.length
    ? employees.reduce((total, employee) => total + employee.salary, 0) / employees.length
    : 0;
  averageSalary.textContent = `Average salary ${formatSalary(average)}`;

  if (!employees.length) {
    const row = document.createElement("tr");
    const cell = document.createElement("td");
    cell.colSpan = 5;
    cell.className = "empty";
    cell.textContent = "Your employee directory is empty.";
    row.appendChild(cell);
    tableBody.appendChild(row);
    return;
  }

  employees.forEach((employee) => {
    const row = document.createElement("tr");
    row.innerHTML = `
      <td>${employee.id}</td>
      <td><strong>${escapeHtml(employee.name)}</strong></td>
      <td>${employee.age}</td>
      <td>${escapeHtml(employee.designation)}</td>
      <td class="number">${formatSalary(employee.salary)}</td>
    `;
    tableBody.appendChild(row);
  });
}

function escapeHtml(value) {
  const element = document.createElement("span");
  element.textContent = value;
  return element.innerHTML;
}

employeeForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  const submitButton = employeeForm.querySelector("button[type='submit']");
  const formData = new FormData(employeeForm);
  const employee = {
    id: Number(formData.get("id")),
    name: formData.get("name").trim(),
    age: Number(formData.get("age")),
    salary: Number(formData.get("salary")),
    designation: formData.get("designation").trim(),
  };

  submitButton.disabled = true;
  setStatus("Adding employee...");

  try {
    const response = await fetch("/employees/", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(employee),
    });

    if (!response.ok) {
      const body = await response.json();
      throw new Error(body.detail?.[0]?.msg || "Could not add employee");
    }

    employeeForm.reset();
    setStatus(`${employee.name} was added.`);
    await loadEmployees();
  } catch (error) {
    setStatus(error.message, true);
  } finally {
    submitButton.disabled = false;
  }
});

refreshButton.addEventListener("click", loadEmployees);
loadEmployees();
