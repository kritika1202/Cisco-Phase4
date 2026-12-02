CREATE DATABASE IF NOT EXISTS employee_db;
USE employee_db;

CREATE TABLE IF NOT EXISTS employees (
  id INT AUTO_INCREMENT PRIMARY KEY,
  first_name VARCHAR(50) NOT NULL,
  last_name VARCHAR(50) NOT NULL,
  email VARCHAR(100) NOT NULL UNIQUE,
  department VARCHAR(50),
  position VARCHAR(50),
  salary DECIMAL(10, 2)
);

INSERT INTO employees (first_name, last_name, email, department, position, salary) VALUES
('John', 'Doe', 'john.doe@example.com', 'Engineering', 'Software Engineer', 75000.00),
('Jane', 'Smith', 'jane.smith@example.com', 'HR', 'HR Manager', 68000.00),
('Ravi', 'Kumar', 'ravi.kumar@example.com', 'Finance', 'Accountant', 60000.00);
