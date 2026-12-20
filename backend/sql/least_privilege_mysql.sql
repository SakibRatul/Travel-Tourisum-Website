-- Least-privilege database user for the Travelista API (MySQL / MariaDB).
-- Only INSERT (public forms) and SELECT (admin reads): no UPDATE, DELETE, DROP.
-- Create the tables first (the API does it on first start, or use schema_mysql.sql),
-- then run this as an administrator. Change the password and host.
CREATE USER 'travelista_app'@'%' IDENTIFIED BY 'CHANGE_ME_LONG_RANDOM';
GRANT SELECT, INSERT ON travelista.bookings TO 'travelista_app'@'%';
GRANT SELECT, INSERT ON travelista.contact_messages TO 'travelista_app'@'%';
GRANT SELECT, INSERT ON travelista.subscribers TO 'travelista_app'@'%';
