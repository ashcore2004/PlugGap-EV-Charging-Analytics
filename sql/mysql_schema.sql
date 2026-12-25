-- MySQL 8.0 / MySQL Workbench
CREATE DATABASE IF NOT EXISTS pluggap;
USE pluggap;
CREATE TABLE IF NOT EXISTS stations (
    station_id INT PRIMARY KEY,
    station_name VARCHAR(180) NOT NULL,
    address VARCHAR(180) NOT NULL,
    city VARCHAR(80) NOT NULL,
    port_type VARCHAR(50) NOT NULL,
    UNIQUE KEY station_identity (station_name,address,port_type)
);
CREATE TABLE IF NOT EXISTS sessions (
    session_id BIGINT PRIMARY KEY,
    station_id INT NOT NULL,
    start_local DATETIME NOT NULL,
    end_local DATETIME NULL,
    arrival_year INT NOT NULL,
    arrival_month CHAR(7) NOT NULL,
    arrival_weekday TINYINT NOT NULL CHECK(arrival_weekday BETWEEN 0 AND 6),
    arrival_hour TINYINT NOT NULL CHECK(arrival_hour BETWEEN 0 AND 23),
    connected_seconds INT NOT NULL CHECK(connected_seconds > 0 AND connected_seconds <= 172800),
    charging_seconds INT NOT NULL CHECK(charging_seconds >= 0 AND charging_seconds <= connected_seconds),
    noncharging_seconds INT NOT NULL CHECK(noncharging_seconds = connected_seconds - charging_seconds),
    energy_kwh DOUBLE NOT NULL CHECK(energy_kwh >= 0),
    positive_charge TINYINT NOT NULL CHECK(positive_charge IN (0,1)),
    timestamp_review TINYINT NOT NULL CHECK(timestamp_review IN (0,1)),
    FOREIGN KEY (station_id) REFERENCES stations(station_id),
    INDEX idx_station_year(station_id,arrival_year),
    INDEX idx_arrival(arrival_weekday,arrival_hour),
    INDEX idx_month(arrival_month)
);
