-- Run this once, as the postgres superuser, to create a dedicated
-- database and role for the AP Invoice Web App's local development.
--
-- Usage (from a PowerShell window):
--   & "C:\Program Files\PostgreSQL\17\bin\psql.exe" -U postgres -f setup_db.sql
-- (it will prompt for your postgres superuser password)

CREATE USER ap_webapp_user WITH PASSWORD 'Qyhje9HKWog5z1jujbflVf8w';
CREATE DATABASE ap_webapp OWNER ap_webapp_user;
GRANT ALL PRIVILEGES ON DATABASE ap_webapp TO ap_webapp_user;
