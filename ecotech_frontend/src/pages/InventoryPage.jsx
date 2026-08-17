import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { api, updateInventoryStatus } from "../services/api.jsx";
import InventoryTable from "../components/InventoryTable.jsx";
import GeminiInsightsPanel from "../components/GeminiInsightsPanel.jsx";

export default function InventoryPage() {
  const [inventory, setInventory] = useState([]);
  const [message, setMessage] = useState("");
  const [geminiReady, setGeminiReady] = useState(null);
  const [busyId, setBusyId] = useState(null);

  const load = async () => {
    const inventoryRes = await api.get("/inventory");
    setInventory(Array.isArray(inventoryRes.data) ? inventoryRes.data : []);
  };

  useEffect(() => {
    load().catch((error) => setMessage(error.response?.data?.error || error.message));
    api.get("/health")
      .then((res) => setGeminiReady(!!res.data.gemini_api))
      .catch(() => setGeminiReady(false));
  }, []);

  const deleteItem = async (id) => {
    setMessage("");
    setBusyId(id);
    try {
      await api.delete(`/inventory/${id}`);
      await load();
    } catch (error) {
      setMessage(error.response?.data?.error || error.message);
    } finally {
      setBusyId(null);
    }
  };

  const markStatus = async (id, status) => {
    setMessage("");
    setBusyId(id);
    try {
      await updateInventoryStatus(id, { status });
      await load();
    } catch (error) {
      setMessage(error.response?.data?.error || error.message);
    } finally {
      setBusyId(null);
    }
  };

  const activeCount = inventory.filter((item) => (item.status || "active") === "active").length;

  return (
    <div className="space-y-6">
      <section className="glass p-6">
        <div className="flex flex-wrap items-end justify-between gap-4">
          <div>
            <p className="page-header">Pantry</p>
            <h1 className="mt-2 text-3xl font-bold tracking-tight">Inventory</h1>
            <p className="mt-2 max-w-2xl text-sm text-slate-300">
              Manage tracked foods, then generate Gemini recipes from what you already have to cut waste.
              Scan receipts on{" "}
              <Link to="/upload" className="text-green-400 underline-offset-2 hover:underline">
                Food Tracking
              </Link>
              .
            </p>
          </div>
          <div className="flex flex-wrap gap-2 text-sm">
            <span className="status-badge-ready">{activeCount} active</span>
            <span className="status-badge-warn">{inventory.length} total</span>
          </div>
        </div>
      </section>

      <GeminiInsightsPanel
        mode="recipes"
        geminiReady={!!geminiReady}
        canGenerate={activeCount > 0}
        emptyHint="Add active inventory items before generating fridge recipes."
      />

      <section className="glass p-6">
        <div className="mb-4 flex items-center justify-between">
          <h2 className="text-xl font-bold">Your items</h2>
          <span className="text-sm text-slate-400">{inventory.length} items</span>
        </div>
        <InventoryTable
          inventory={inventory}
          onDelete={deleteItem}
          onMarkStatus={markStatus}
          busyId={busyId}
        />
      </section>

      {message && <p className="text-sm text-amber-300">{message}</p>}
    </div>
  );
}
