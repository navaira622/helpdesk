-- IT Help Desk database schema (SQLite). Generated from the SQLAlchemy models in app.py.
-- The app creates these tables automatically on first run; this file is for the report.

CREATE TABLE attachment (
	id INTEGER NOT NULL, 
	ticket_id INTEGER NOT NULL, 
	user_id INTEGER, 
	filename VARCHAR(200) NOT NULL, 
	stored_name VARCHAR(100) NOT NULL, 
	size INTEGER, 
	uploaded_at DATETIME, 
	PRIMARY KEY (id), 
	FOREIGN KEY(ticket_id) REFERENCES ticket (id), 
	FOREIGN KEY(user_id) REFERENCES user (id)
);

CREATE TABLE notification (
	id INTEGER NOT NULL, 
	user_id INTEGER NOT NULL, 
	ticket_id INTEGER, 
	message VARCHAR(300) NOT NULL, 
	is_read BOOLEAN, 
	created_at DATETIME, 
	PRIMARY KEY (id), 
	FOREIGN KEY(user_id) REFERENCES user (id), 
	FOREIGN KEY(ticket_id) REFERENCES ticket (id)
);

CREATE TABLE setting (
	"key" VARCHAR(50) NOT NULL, 
	value VARCHAR(200), 
	PRIMARY KEY ("key")
);

CREATE TABLE ticket (
	id INTEGER NOT NULL, 
	title VARCHAR(200) NOT NULL, 
	description TEXT NOT NULL, 
	category VARCHAR(20) NOT NULL, 
	priority VARCHAR(20), 
	status VARCHAR(20), 
	requester_id INTEGER, 
	technician_id INTEGER, 
	created_at DATETIME, 
	updated_at DATETIME, 
	resolved_at DATETIME, 
	closed_at DATETIME, 
	resolution TEXT, 
	rating INTEGER, 
	feedback TEXT, 
	PRIMARY KEY (id), 
	FOREIGN KEY(requester_id) REFERENCES user (id), 
	FOREIGN KEY(technician_id) REFERENCES user (id)
);

CREATE TABLE ticket_history (
	id INTEGER NOT NULL, 
	ticket_id INTEGER, 
	user_id INTEGER, 
	action VARCHAR(200), 
	notes TEXT, 
	timestamp DATETIME, 
	PRIMARY KEY (id), 
	FOREIGN KEY(ticket_id) REFERENCES ticket (id), 
	FOREIGN KEY(user_id) REFERENCES user (id)
);

CREATE TABLE user (
	id INTEGER NOT NULL, 
	name VARCHAR(100) NOT NULL, 
	email VARCHAR(120) NOT NULL, 
	password_hash VARCHAR(200) NOT NULL, 
	role VARCHAR(20), 
	active BOOLEAN, 
	created_at DATETIME, 
	last_login DATETIME, 
	PRIMARY KEY (id), 
	UNIQUE (email)
);
