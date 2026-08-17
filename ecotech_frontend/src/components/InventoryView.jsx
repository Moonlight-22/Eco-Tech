import InventoryTable from "./InventoryTable";

export default function InventoryView({ inventory, foodItems, itemForm, loading, onFormChange, onAdd, onDelete }) {
  return (
    <section className="two-column">
      <div className="wide-panel">
        <div className="panel-title"><h1>Manual item addition</h1><span>Inventory</span></div>
        <form className="item-form" onSubmit={onAdd}>
          <label>Food item<input list="food-list" value={itemForm.food_name} onChange={(e) => onFormChange({ ...itemForm, food_name: e.target.value })} /></label>
          <datalist id="food-list">{foodItems.map((item) => <option key={item.name} value={item.name} />)}</datalist>
          <label>Category<input value={itemForm.category} onChange={(e) => onFormChange({ ...itemForm, category: e.target.value })} /></label>
          <label>Quantity<input type="number" min="0.1" step="0.1" value={itemForm.quantity} onChange={(e) => onFormChange({ ...itemForm, quantity: e.target.value })} /></label>
          <label>Unit<input value={itemForm.unit} onChange={(e) => onFormChange({ ...itemForm, unit: e.target.value })} /></label>
          <label>Expiry date<input type="date" value={itemForm.expiry_date} onChange={(e) => onFormChange({ ...itemForm, expiry_date: e.target.value })} /></label>
          <button className="green-button" disabled={loading}>Add item</button>
        </form>
      </div>
      <div className="wide-panel">
        <div className="panel-title"><h1>Inventory list</h1><span>{inventory.length} items</span></div>
        <InventoryTable inventory={inventory} onDelete={onDelete} />
      </div>
    </section>
  );
}
