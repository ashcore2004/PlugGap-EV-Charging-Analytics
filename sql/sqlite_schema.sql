PRAGMA foreign_keys = ON;
CREATE TABLE stations (
    station_id INTEGER PRIMARY KEY,
    station_name TEXT NOT NULL,
    address TEXT NOT NULL,
    city TEXT NOT NULL,
    port_type TEXT NOT NULL,
    UNIQUE(station_name,address,port_type)
);
CREATE TABLE sessions (
    session_id INTEGER PRIMARY KEY,
    station_id INTEGER NOT NULL REFERENCES stations(station_id),
    start_local TEXT NOT NULL,
    end_local TEXT,
    arrival_year INTEGER NOT NULL,
    arrival_month TEXT NOT NULL,
    arrival_weekday INTEGER NOT NULL CHECK(arrival_weekday BETWEEN 0 AND 6),
    arrival_hour INTEGER NOT NULL CHECK(arrival_hour BETWEEN 0 AND 23),
    connected_seconds INTEGER NOT NULL CHECK(connected_seconds > 0 AND connected_seconds <= 172800),
    charging_seconds INTEGER NOT NULL CHECK(charging_seconds >= 0 AND charging_seconds <= connected_seconds),
    noncharging_seconds INTEGER NOT NULL CHECK(noncharging_seconds = connected_seconds - charging_seconds),
    energy_kwh REAL NOT NULL CHECK(energy_kwh >= 0),
    positive_charge INTEGER NOT NULL CHECK(positive_charge IN (0,1)),
    timestamp_review INTEGER NOT NULL CHECK(timestamp_review IN (0,1))
);
CREATE INDEX idx_sessions_station_year ON sessions(station_id, arrival_year);
CREATE INDEX idx_sessions_arrival ON sessions(arrival_weekday, arrival_hour);
CREATE INDEX idx_sessions_month ON sessions(arrival_month);
