USE ecotech;

-- Link nutrition reference rows to catalog food items (optional, 0..1 per food item).
ALTER TABLE food_item_reference_data
  ADD COLUMN IF NOT EXISTS food_item_id INT NULL,
  ADD CONSTRAINT fk_reference_food_item
    FOREIGN KEY (food_item_id) REFERENCES food_items(id) ON DELETE SET NULL;

-- Inventory foreign keys to food catalog and nutrition reference.
ALTER TABLE inventory
  ADD COLUMN IF NOT EXISTS food_item_id INT NULL,
  ADD COLUMN IF NOT EXISTS reference_data_id INT NULL,
  ADD CONSTRAINT fk_inventory_food_item
    FOREIGN KEY (food_item_id) REFERENCES food_items(id) ON DELETE SET NULL,
  ADD CONSTRAINT fk_inventory_reference
    FOREIGN KEY (reference_data_id) REFERENCES food_item_reference_data(id) ON DELETE SET NULL;

UPDATE food_item_reference_data r
JOIN food_items f ON LOWER(f.name) = LOWER(r.food_name)
SET r.food_item_id = f.id
WHERE r.food_item_id IS NULL;

UPDATE inventory i
JOIN food_items f ON LOWER(f.name) = LOWER(i.food_name)
SET i.food_item_id = f.id
WHERE i.food_item_id IS NULL;

UPDATE inventory i
JOIN food_item_reference_data r ON LOWER(r.food_name) = LOWER(i.food_name)
SET i.reference_data_id = r.id
WHERE i.reference_data_id IS NULL;
