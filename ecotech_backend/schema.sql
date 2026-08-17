CREATE DATABASE IF NOT EXISTS ecotech;
USE ecotech;

CREATE TABLE IF NOT EXISTS users (
  id INT AUTO_INCREMENT PRIMARY KEY,
  name VARCHAR(120) NOT NULL UNIQUE,
  email VARCHAR(180) NOT NULL UNIQUE,
  password_hash VARCHAR(255) NOT NULL,
  role ENUM('user', 'admin') NOT NULL DEFAULT 'user',
  age INT NULL,
  gender VARCHAR(30) NULL,
  weight_kg FLOAT NULL,
  height_cm FLOAT NULL,
  activity_level VARCHAR(40) NULL,
  daily_calorie_goal INT NULL,
  account_status ENUM('active', 'banned') NOT NULL DEFAULT 'active',
  avatar_filename VARCHAR(255) NULL,
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS inventory (
  id INT AUTO_INCREMENT PRIMARY KEY,
  user_id INT NOT NULL,
  food_name VARCHAR(120) NOT NULL,
  category VARCHAR(80) NOT NULL,
  quantity DECIMAL(8,2) NOT NULL DEFAULT 1,
  unit VARCHAR(30) NOT NULL DEFAULT 'item',
  quantity_grams FLOAT NULL,
  carbon_kg DECIMAL(10,3) NOT NULL DEFAULT 0,
  carbon_total FLOAT NULL,
  calories_total INT NULL,
  expiry_date DATE NULL,
  consumed_date DATE NULL,
  status ENUM('active', 'expired', 'consumed') NOT NULL DEFAULT 'active',
  source VARCHAR(40) NOT NULL DEFAULT 'manual',
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS uploads (
  id INT AUTO_INCREMENT PRIMARY KEY,
  user_id INT NOT NULL,
  filename VARCHAR(255) NOT NULL,
  extracted_text TEXT,
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);
