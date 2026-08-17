USE ecotech;

-- Drop FK from inventory to reference table, then remove the table.
ALTER TABLE inventory DROP FOREIGN KEY IF EXISTS fk_inventory_reference;
ALTER TABLE inventory DROP COLUMN IF EXISTS reference_data_id;

DROP TABLE IF EXISTS food_item_reference_data;
