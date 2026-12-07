const loginView = document.querySelector("#login-view");
const directoryView = document.querySelector("#directory-view");
const sessionControls = document.querySelector("#session-controls");
const loginForm = document.querySelector("#login-form");
const loginMessage = document.querySelector("#login-message");
const directoryMessage = document.querySelector("#directory-message");
const employeeDialog = document.querySelector("#employee-dialog");
const employeeForm = document.querySelector("#employee-form");
const employeeRows = document.querySelector("#employee-rows");
const employeeSearch = document.querySelector("#employee-search");
let authorization = "";
let employees = [];

function encodeCredentials(username, password) {
  const bytes = new TextEncoder().encode(`${username}:${password}`);
  return `Basic ${btoa(String.fromCharCode(...bytes))}`;
}

function showLogin(message = "") {
  authorization = "";
  employees = [];
  loginView.hidden = false;
  directoryView.hidden = true;
  sessionControls.hidden = true;
  loginMessage.textContent = message;
}

function showDirectory() {
  loginView.hidden = true;
  directoryView.hidden = false;
  sessionControls.hidden = false;
  loginMessage.textContent = "";
}

async function request(path, options = {}) {
  const response = await fetch(path, {
    ...options,
    headers: {
      Authorization: authorization,
      ...(options.body ? { "Content-Type": "application/json" } : {}),
      ...options.headers,
    },
  });

  if (response.status === 401) {
    showLogin("Your session ended. Sign in again to continue.");
    throw new Error("Sign-in required");
  }
  if (!response.ok) {
    const body = await response.json().catch(() => ({}));
    throw new Error(body.detail || `Request failed (${response.status})`);
  }
  return response.status === 204 ? null : response.json();
}

function setDirectoryMessage(message = "", isError = false) {
  directoryMessage.textContent = message;
  directoryMessage.hidden = !message;
  directoryMessage.classList.toggle("notice-error", isError);
}

function renderEmployees() {
  const query = employeeSearch.value.trim().toLocaleLowerCase();
  const filtered = employees.filter((employee) =>
    `${employee.name} ${employee.department}`.toLocaleLowerCase().includes(query),
  );
  employeeRows.replaceChildren();
  document.querySelector("#employee-count").textContent =
    `${employees.length} ${employees.length === 1 ? "person" : "people"}`;

  for (const employee of filtered) {
    const row = document.createElement("tr");
    const nameCell = document.createElement("td");
    const departmentCell = document.createElement("td");
    const actionsCell = document.createElement("td");
    const actions = document.createElement("div");
    const editButton = document.createElement("button");
    const deleteButton = document.createElement("button");

    nameCell.className = "employee-name";
    nameCell.textContent = employee.name;
    departmentCell.textContent = employee.department;
    actions.className = "row-actions";
    editButton.type = "button";
    editButton.className = "text-button";
    editButton.textContent = "Edit";
    editButton.addEventListener("click", () => openEmployeeDialog(employee));
    deleteButton.type = "button";
    deleteButton.className = "text-button text-button-danger";
    deleteButton.textContent = "Delete";
    deleteButton.addEventListener("click", () => deleteEmployee(employee));
    actions.append(editButton, deleteButton);
    actionsCell.append(actions);
    row.append(nameCell, departmentCell, actionsCell);
    employeeRows.append(row);
  }

  const hasEmployees = employees.length > 0;
  document.querySelector("#empty-state").hidden = hasEmployees;
  document.querySelector("#no-results").hidden = !hasEmployees || filtered.length > 0;
  document.querySelector("#employee-table").hidden = filtered.length === 0;
}

async function loadEmployees() {
  employees = await request("/employees");
  renderEmployees();
}

function openEmployeeDialog(employee = null) {
  employeeForm.reset();
  document.querySelector("#employee-id").value = employee?.id ?? "";
  document.querySelector("#employee-name").value = employee?.name ?? "";
  document.querySelector("#employee-department").value = employee?.department ?? "";
  document.querySelector("#dialog-title").textContent = employee ? "Edit employee" : "Add employee";
  document.querySelector("#save-employee").textContent = employee ? "Save changes" : "Save employee";
  document.querySelector("#employee-form-message").textContent = "";
  employeeDialog.showModal();
  document.querySelector("#employee-name").focus();
}

async function deleteEmployee(employee) {
  if (!window.confirm(`Delete ${employee.name} from the directory?`)) return;
  setDirectoryMessage();
  try {
    await request(`/employees/${employee.id}`, { method: "DELETE" });
    await loadEmployees();
    setDirectoryMessage(`${employee.name} was removed.`);
  } catch (error) {
    setDirectoryMessage(error.message, true);
  }
}

loginForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  const formData = new FormData(loginForm);
  authorization = encodeCredentials(formData.get("username"), formData.get("password"));
  const button = document.querySelector("#login-button");
  button.disabled = true;
  button.textContent = "Signing in...";
  loginMessage.textContent = "";
  try {
    await loadEmployees();
    showDirectory();
    loginForm.reset();
  } catch (error) {
    authorization = "";
    loginMessage.textContent = error.message === "Sign-in required"
      ? "Username or password is incorrect."
      : error.message;
  } finally {
    button.disabled = false;
    button.innerHTML = 'Continue <span aria-hidden="true">→</span>';
  }
});

document.querySelector("#logout-button").addEventListener("click", () => {
  showLogin();
  loginForm.reset();
  employeeSearch.value = "";
});

document.querySelector("#add-button").addEventListener("click", () => openEmployeeDialog());
document.querySelector("#close-dialog").addEventListener("click", () => employeeDialog.close());
document.querySelector("#cancel-dialog").addEventListener("click", () => employeeDialog.close());
employeeSearch.addEventListener("input", renderEmployees);

employeeForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  const employeeId = document.querySelector("#employee-id").value;
  const payload = {
    name: document.querySelector("#employee-name").value,
    department: document.querySelector("#employee-department").value,
  };
  const saveButton = document.querySelector("#save-employee");
  saveButton.disabled = true;
  document.querySelector("#employee-form-message").textContent = "";
  try {
    await request(employeeId ? `/employees/${employeeId}` : "/employees", {
      method: employeeId ? "PUT" : "POST",
      body: JSON.stringify(payload),
    });
    await loadEmployees();
    employeeDialog.close();
    setDirectoryMessage(employeeId ? "Employee details updated." : "Employee added.");
  } catch (error) {
    document.querySelector("#employee-form-message").textContent = error.message;
  } finally {
    saveButton.disabled = false;
  }
});