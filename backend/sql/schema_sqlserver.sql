-- Travelista database schema (SQL Server)
-- Generated from backend/app/models.py. The API creates these tables itself on
-- first start; use this file only if you prefer to create them by hand.
-- Give the API a database user that can only SELECT/INSERT/UPDATE on these
-- tables (no DROP, no ALTER, no access to other schemas).

CREATE TABLE bookings (
	id INTEGER NOT NULL IDENTITY, 
	name VARCHAR(80) NOT NULL, 
	email VARCHAR(120) NOT NULL, 
	phone VARCHAR(15) NOT NULL, 
	start_date DATETIME NOT NULL, 
	end_date DATETIME NOT NULL, 
	package VARCHAR(40) NOT NULL, 
	people INTEGER NOT NULL, 
	comments TEXT NOT NULL, 
	status VARCHAR(20) NOT NULL, 
	ip_hash VARCHAR(64) NOT NULL, 
	created_at DATETIMEOFFSET NOT NULL, 
	PRIMARY KEY (id), 
	CONSTRAINT ck_bookings_people CHECK (people BETWEEN 1 AND 50), 
	CONSTRAINT ck_bookings_dates CHECK (end_date >= start_date)
);

CREATE INDEX ix_bookings_email ON bookings (email);
CREATE INDEX ix_bookings_created_at ON bookings (created_at);

CREATE TABLE contact_messages (
	id INTEGER NOT NULL IDENTITY, 
	name VARCHAR(80) NOT NULL, 
	email VARCHAR(120) NOT NULL, 
	subject VARCHAR(150) NOT NULL, 
	message TEXT NOT NULL, 
	ip_hash VARCHAR(64) NOT NULL, 
	created_at DATETIMEOFFSET NOT NULL, 
	PRIMARY KEY (id)
);

CREATE INDEX ix_contact_messages_created_at ON contact_messages (created_at);
CREATE INDEX ix_contact_messages_email ON contact_messages (email);

CREATE TABLE newsletter_subscribers (
	id INTEGER NOT NULL IDENTITY, 
	email VARCHAR(120) NOT NULL, 
	ip_hash VARCHAR(64) NOT NULL, 
	created_at DATETIMEOFFSET NOT NULL, 
	PRIMARY KEY (id), 
	CONSTRAINT uq_subscribers_email UNIQUE (email)
);


