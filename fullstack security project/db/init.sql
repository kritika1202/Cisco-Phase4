CREATE DATABASE IF NOT EXISTS employee_demo CHARACTER SET utf8mb4 COLLATE utf8mb4_bin;

CREATE USER IF NOT EXISTS 'employee_app'@'127.0.0.1'
  IDENTIFIED BY 'local-demo-database-password';
ALTER USER 'employee_app'@'127.0.0.1'
  IDENTIFIED BY 'local-demo-database-password';
GRANT SELECT, INSERT, UPDATE, DELETE ON employee_demo.*
  TO 'employee_app'@'127.0.0.1';

USE employee_demo;

CREATE TABLE IF NOT EXISTS users (
  id INT AUTO_INCREMENT PRIMARY KEY,
  username VARCHAR(100) NOT NULL UNIQUE,
  password VARCHAR(255) NOT NULL
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS employees (
  id INT AUTO_INCREMENT PRIMARY KEY,
  name VARCHAR(100) NOT NULL,
  department VARCHAR(100) NOT NULL
) ENGINE=InnoDB;

INSERT IGNORE INTO users (username, password)
VALUES ('demo', 'local-demo-password');

INSERT INTO employees (name, department)
SELECT 'Alex Morgan', 'Engineering'
WHERE NOT EXISTS (SELECT 1 FROM employees);

INSERT INTO employees (name, department)
SELECT 'Sam Rivera', 'Human Resources'
WHERE NOT EXISTS (SELECT 1 FROM employees WHERE name = 'Sam Rivera');

INSERT INTO employees (name, department)
SELECT 'Taylor Lee', 'Finance'
WHERE NOT EXISTS (SELECT 1 FROM employees WHERE name = 'Taylor Lee');
