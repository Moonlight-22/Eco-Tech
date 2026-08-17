const LIQUID_CATEGORIES = ["beverages", "beverage", "drinks", "drink", "liquid"];
const LIQUID_FOODS = ["milk", "juice", "water", "oil", "soup", "tea", "coffee", "soda", "wine", "beer"];

export function isLiquid(category = "", foodName = "") {
  const categoryValue = category.toLowerCase();
  const foodValue = foodName.toLowerCase();

  if (LIQUID_CATEGORIES.some((item) => categoryValue.includes(item))) {
    return true;
  }
  if (categoryValue.includes("dairy") && ["milk", "yogurt", "cream"].some((item) => foodValue.includes(item))) {
    return true;
  }
  return LIQUID_FOODS.some((item) => foodValue.includes(item));
}

export function defaultUnit(category = "", foodName = "") {
  return isLiquid(category, foodName) ? "L" : "g";
}

export function quantityLabel(category = "", foodName = "") {
  return isLiquid(category, foodName) ? "Quantity (L)" : "Quantity (g)";
}
