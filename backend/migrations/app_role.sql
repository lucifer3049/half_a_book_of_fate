-- Creates the runtime account `hbof_app`, once per server and before the first migration.
-- Run with psql by an administrator; the password comes from HBOF_DB_APP_PASSWORD.
\set ON_ERROR_STOP on
\getenv app_password HBOF_DB_APP_PASSWORD
CREATE ROLE hbof_app LOGIN PASSWORD :'app_password';
