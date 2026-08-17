import Metric from "./Metric";

export default function AccountView({ user }) {
  return (
    <section className="wide-panel">
      <div className="panel-title"><h1>Account</h1><span>{user.role}</span></div>
      <div className="account-grid">
        <Metric label="Name" value={user.name} />
        <Metric label="Email" value={user.email} />
        <Metric label="Role" value={user.role} />
      </div>
    </section>
  );
}
