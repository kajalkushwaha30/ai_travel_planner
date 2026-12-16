-- Generated from the application models. No passwords or account data are included.

CREATE DATABASE IF NOT EXISTS travel_planner CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

USE travel_planner;


CREATE TABLE destination (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	name VARCHAR(100) NOT NULL, 
	country VARCHAR(100), 
	latitude FLOAT NOT NULL, 
	longitude FLOAT NOT NULL, 
	description TEXT, 
	data JSON NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (name)
)

;


CREATE TABLE user (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	name VARCHAR(100) NOT NULL, 
	email VARCHAR(254) NOT NULL, 
	password_hash VARCHAR(255) NOT NULL, 
	`role` VARCHAR(20) NOT NULL, 
	active BOOL NOT NULL, 
	created_at DATETIME, 
	PRIMARY KEY (id), 
	UNIQUE (email)
)

;


CREATE TABLE trip (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	user_id INTEGER NOT NULL, 
	destination_id INTEGER NOT NULL, 
	title VARCHAR(200) NOT NULL, 
	requirements JSON NOT NULL, 
	budget NUMERIC(12, 2) NOT NULL, 
	status VARCHAR(20), 
	created_at DATETIME, 
	updated_at DATETIME, 
	PRIMARY KEY (id), 
	FOREIGN KEY(user_id) REFERENCES user (id), 
	FOREIGN KEY(destination_id) REFERENCES destination (id)
)

;


CREATE TABLE chat_message (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	trip_id INTEGER NOT NULL, 
	`role` VARCHAR(20) NOT NULL, 
	content TEXT NOT NULL, 
	created_at DATETIME, 
	PRIMARY KEY (id), 
	FOREIGN KEY(trip_id) REFERENCES trip (id)
)

;


CREATE TABLE feedback (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	user_id INTEGER NOT NULL, 
	trip_id INTEGER NOT NULL, 
	rating INTEGER NOT NULL, 
	comment TEXT, 
	created_at DATETIME, 
	PRIMARY KEY (id), 
	UNIQUE (user_id, trip_id), 
	FOREIGN KEY(user_id) REFERENCES user (id), 
	FOREIGN KEY(trip_id) REFERENCES trip (id)
)

;


CREATE TABLE itinerary_version (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	trip_id INTEGER NOT NULL, 
	number INTEGER NOT NULL, 
	plan JSON NOT NULL, 
	created_at DATETIME, 
	PRIMARY KEY (id), 
	UNIQUE (trip_id, number), 
	FOREIGN KEY(trip_id) REFERENCES trip (id)
)

;