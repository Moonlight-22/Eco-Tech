CREATE DATABASE IF NOT EXISTS ecotech;
USE ecotech;

-- User profile fields for BMR calculator
ALTER TABLE users ADD COLUMN IF NOT EXISTS age INT NULL;
ALTER TABLE users ADD COLUMN IF NOT EXISTS gender VARCHAR(30) NULL;
ALTER TABLE users ADD COLUMN IF NOT EXISTS weight_kg FLOAT NULL;
ALTER TABLE users ADD COLUMN IF NOT EXISTS height_cm FLOAT NULL;
ALTER TABLE users ADD COLUMN IF NOT EXISTS activity_level VARCHAR(40) NULL;
ALTER TABLE users ADD COLUMN IF NOT EXISTS daily_calorie_goal INT NULL;

-- Inventory tracking fields
ALTER TABLE inventory ADD COLUMN IF NOT EXISTS quantity_grams FLOAT NULL;
ALTER TABLE inventory ADD COLUMN IF NOT EXISTS calories_total INT NULL;
ALTER TABLE inventory ADD COLUMN IF NOT EXISTS carbon_total FLOAT NULL;
ALTER TABLE inventory ADD COLUMN IF NOT EXISTS consumed_date DATE NULL;
ALTER TABLE inventory ADD COLUMN IF NOT EXISTS status ENUM('active','expired','consumed') NOT NULL DEFAULT 'active';

CREATE TABLE IF NOT EXISTS food_item_reference_data (
  id INT AUTO_INCREMENT PRIMARY KEY,
  food_name VARCHAR(160) NOT NULL UNIQUE,
  category VARCHAR(80) NOT NULL,
  calories_per_100g INT NOT NULL,
  carbon_footprint_kgCO2e FLOAT NOT NULL
);

INSERT INTO food_item_reference_data
  (food_name, category, calories_per_100g, carbon_footprint_kgCO2e)
VALUES
  ('Rice', 'Grains', 130, 2.70),
  ('Bread', 'Grains', 265, 1.10),
  ('Milk', 'Dairy', 42, 1.30),
  ('Eggs', 'Meat', 155, 4.80),
  ('Chicken', 'Meat', 239, 6.90),
  ('Beef', 'Meat', 250, 27.00),
  ('Apple', 'Fruit', 52, 0.40),
  ('Banana', 'Fruit', 89, 0.70),
  ('Tomato', 'Vegetables', 18, 1.40),
  ('Potato', 'Vegetables', 77, 0.30),
  ('Lettuce', 'Vegetables', 15, 0.60),
  ('Cheese', 'Dairy', 402, 8.50),
  ('Salmon', 'Seafood', 208, 5.40),
  ('Shrimp', 'Seafood', 99, 3.00),
  ('Pasta', 'Grains', 131, 1.40)
ON DUPLICATE KEY UPDATE
  category = VALUES(category),
  calories_per_100g = VALUES(calories_per_100g),
  carbon_footprint_kgCO2e = VALUES(carbon_footprint_kgCO2e);
