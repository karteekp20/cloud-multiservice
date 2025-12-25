-- Initialize PostgreSQL database for Account Service
-- Extensions
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pgcrypto";

-- Create audit schema for audit logs
CREATE SCHEMA IF NOT EXISTS audit;
