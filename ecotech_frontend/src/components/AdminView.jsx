import Metric from "./Metric";

export default function AdminView({ admin }) {
  return (
    <section className="wide-panel">
      <div className="panel-title"><h1>Admin management</h1><span>admin / admin</span></div>
      <p className="muted-copy">Only the seeded admin account can access this page. Registered users are always created with the user role.</p>
      <div className="metric-row admin-row">
        <Metric label="Users" value={admin?.users ?? 0} />
        <Metric label="Inventory" value={admin?.inventory_items ?? 0} />
        <Metric label="Uploads" value={admin?.uploads ?? 0} />
      </div>
    </section>
  );
}
