-- Enable PostGIS and pgcrypto extensions for VYUHA TRACE
CREATE EXTENSION IF NOT EXISTS postgis;
CREATE EXTENSION IF NOT EXISTS pgcrypto;

-- Ensure UTC timezone
ALTER DATABASE vyuha_trace SET timezone TO 'UTC';
