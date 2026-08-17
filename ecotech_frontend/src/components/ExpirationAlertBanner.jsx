export default function ExpirationAlertBanner({ alerts }) {
  if (!alerts?.length) return null;

  return (
    <section className="glass mb-6 border border-amber-500/30 p-5" style={{ background: "rgba(245, 158, 11, 0.08)" }}>
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <p className="text-xs uppercase tracking-[0.2em] text-amber-300">Expiration Alert</p>
          <h2 className="mt-1 text-xl font-bold text-amber-100">
            {alerts.length} item{alerts.length > 1 ? "s" : ""} expiring within 3 days
          </h2>
          <p className="mt-2 text-sm text-amber-100/80">Use these items soon to reduce food waste and carbon impact.</p>
        </div>
        <div className="flex flex-wrap gap-2">
          {alerts.slice(0, 4).map((item) => (
            <span key={item.id} className="status-badge-warn px-3 py-1 text-sm">
              {item.food_name}
            </span>
          ))}
        </div>
      </div>
    </section>
  );
}
