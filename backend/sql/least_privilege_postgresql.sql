-- Least-privilege database user for the Travelista API (PostgreSQL).
-- The public endpoints only INSERT; the read-only admin endpoints only SELECT.
-- Nothing ever UPDATEs or DELETEs, so the API user is not allowed to. A
-- stolen API password therefore cannot erase, alter or drop any data.
--
-- 1. Run as the database owner, once, after the API has created the tables
--    (or after running schema_postgresql.sql). Change the password first.
-- 2. Put the app user in DATABASE_URL.
CREATE ROLE travelista_app LOGIN PASSWORD 'CHANGE_ME_LONG_RANDOM' NOSUPERUSER NOCREATEDB NOCREATEROLE;
REVOKE ALL ON SCHEMA public FROM PUBLIC;
GRANT USAGE ON SCHEMA public TO travelista_app;
GRANT SELECT, INSERT ON bookings, contact_messages, subscribers TO travelista_app;
GRANT USAGE ON ALL SEQUENCES IN SCHEMA public TO travelista_app;
