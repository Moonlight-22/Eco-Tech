import { Doughnut } from "react-chartjs-2";
import InventoryTable from "./InventoryTable";
import EmptyState from "./EmptyState";

export default function ReportsView({ dashboard, chartData, inventory }) {
  return (
    <section className="two-column">
      <div className="wide-panel chart-card">
        <div className="panel-title"><h1>Weekly report</h1><span>Carbon</span></div>
        {dashboard?.category_carbon?.length ? <Doughnut data={chartData} /> : <EmptyState text="No report data yet." />}
      </div>
      <div className="wide-panel">
        <div className="panel-title"><h1>Recent records</h1><span>{inventory.length}</span></div>
        <InventoryTable inventory={inventory.slice(0, 6)} compact />
      </div>
    </section>
  );
}
