function formatExpiry(value) {
  if (!value) return "—";
  const date = new Date(`${String(value).slice(0, 10)}T00:00:00`);
  if (Number.isNaN(date.getTime())) return value;
  return date.toLocaleDateString(undefined, { year: "numeric", month: "short", day: "numeric" });
}

export default function InventoryTable({ inventory, onDelete, onMarkStatus, compact = false, busyId = null }) {
  if (!inventory.length) {
    return <p className="text-sm text-slate-400">No inventory records yet.</p>;
  }

  return (
    <div className="overflow-x-auto">
      <table className="min-w-full text-left text-sm">
        <thead className="text-slate-400">
          <tr>
            <th className="py-2 pr-4">Item</th>
            <th className="py-2 pr-4">Qty</th>
            <th className="py-2 pr-4">Calories</th>
            <th className="py-2 pr-4">Carbon</th>
            <th className="py-2 pr-4">Expiry date</th>
            <th className="py-2 pr-4">Status</th>
            {!compact && <th className="py-2">Actions</th>}
          </tr>
        </thead>
        <tbody>
          {inventory.map((item) => {
            const status = (item.status || "active").toLowerCase();
            const busy = busyId === item.id;
            return (
              <tr key={item.id} className="border-t border-white/10">
                <td className="py-3 pr-4">
                  <strong>{item.food_name}</strong>
                  <div className="text-xs text-slate-400">{item.category}</div>
                </td>
                <td className="py-3 pr-4">{item.quantity} {item.unit}</td>
                <td className="py-3 pr-4">{item.calories_total ?? "-"}</td>
                <td className="py-3 pr-4">{item.carbon_total ?? item.carbon_kg} kg</td>
                <td className="py-3 pr-4">
                  <div>{formatExpiry(item.expiry_date)}</div>
                  {item.expiry_alert && item.expiry_alert !== "fresh" && item.expiry_alert !== "unknown" && (
                    <div className="mt-0.5 text-xs uppercase text-amber-300">{item.expiry_alert}</div>
                  )}
                </td>
                <td className="py-3 pr-4">
                  <span className="status-badge-ready px-2 py-1 text-xs uppercase">{status}</span>
                </td>
                {!compact && (
                  <td className="py-3">
                    <div className="flex flex-wrap gap-2">
                      {onMarkStatus && status === "active" && (
                        <>
                          <button
                            type="button"
                            className="text-green-400 hover:underline disabled:opacity-40"
                            disabled={busy}
                            onClick={() => onMarkStatus(item.id, "consumed")}
                          >
                            Consumed
                          </button>
                          <button
                            type="button"
                            className="text-orange-300 hover:underline disabled:opacity-40"
                            disabled={busy}
                            onClick={() => onMarkStatus(item.id, "expired")}
                          >
                            Expired
                          </button>
                        </>
                      )}
                      {onMarkStatus && status !== "active" && (
                        <button
                          type="button"
                          className="text-sky-300 hover:underline disabled:opacity-40"
                          disabled={busy}
                          onClick={() => onMarkStatus(item.id, "active")}
                        >
                          Restore
                        </button>
                      )}
                      {onDelete && (
                        <button
                          type="button"
                          className="text-red-300 hover:underline disabled:opacity-40"
                          disabled={busy}
                          onClick={() => onDelete(item.id)}
                        >
                          Remove
                        </button>
                      )}
                    </div>
                  </td>
                )}
              </tr>
            );
          })}
        </tbody>
      </table>
    </div>
  );
}
