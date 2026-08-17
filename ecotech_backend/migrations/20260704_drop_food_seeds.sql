USE ecotech;

ALTER TABLE inventory DROP FOREIGN KEY IF EXISTS fk_inventory_food_item;
ALTER TABLE inventory DROP COLUMN IF EXISTS food_item_id;

DROP TABLE IF EXISTS food_item_reference_data;
DROP TABLE IF EXISTS food_items;
