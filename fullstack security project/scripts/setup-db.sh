#!/usr/bin/env bash
set -euo pipefail

ROOT_USER="${MYSQL_ROOT_USER:-root}"

mysql -u "$ROOT_USER" -p < db/init.sql
mysql -h 127.0.0.1 -P 3306 -u employee_app -plocal-demo-database-password -D employee_demo -e "SELECT 1"
