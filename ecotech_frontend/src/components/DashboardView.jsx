import { Bar } from "react-chartjs-2";
import Metric from "./Metric";
import EmptyState from "./EmptyState";
import dashboardImage from "../assets/image.png";

export default function DashboardView({ dashboard, chartData }) {
  return (
    <>
      <section className="hero-panel">
        <div className="hero-copy">
          <p className="small-label">EcoTech overview</p>
          <h1>Carbon footprint and food waste dashboard</h1>
          <p>Monitor pantry data, carbon totals, uploaded image results, and weekly household sustainability activity.</p>
        </div>
        <div className="hero-visual">
          <img src={dashboardImage} alt="EcoTech sustainable lifestyle" />
        </div>
      </section>
      <section className="metric-row">
        <Metric label="Items" value={dashboard?.total_items ?? 0} />
        <Metric label="Carbon" value={`${dashboard?.total_carbon ?? 0} kg`} />
        <Metric label="Use soon" value={dashboard?.urgent_items ?? 0} />
        <Metric label="Trees" value={dashboard?.saved_tree_equivalent ?? 0} />
      </section>
      <section className="wide-panel">
        <div className="panel-title">
          <h2>Category impact</h2>
          <span>kg CO2e</span>
        </div>
        {dashboard?.category_carbon?.length ? <Bar data={chartData} options={{ plugins: { legend: { display: false } } }} /> : <EmptyState text="Add inventory items to show carbon data." />}
      </section>
    </>
  );
}
