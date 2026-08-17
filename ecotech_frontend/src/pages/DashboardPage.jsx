import { useEffect, useMemo, useState } from "react";
import dashboardImage from "../assets/image.png";
import { api } from "../services/api.jsx";
import ExpirationAlertBanner from "../components/ExpirationAlertBanner.jsx";
import CalorieDashboard from "../components/CalorieDashboard.jsx";
import CarbonDashboard from "../components/CarbonDashboard.jsx";
import InventoryTable from "../components/InventoryTable.jsx";
import GeminiInsightsPanel from "../components/GeminiInsightsPanel.jsx";
import EcoScoreCard from "../components/EcoScoreCard.jsx";

function useCountUp(target, duration = 700, enabled = true) {
  const [value, setValue] = useState(0);

  useEffect(() => {
    if (!enabled) {
      setValue(Number(target) || 0);
      return undefined;
    }
    const end = Number.isFinite(Number(target)) ? Number(target) : 0;
    let frame = 0;
    const start = performance.now();

    const tick = (now) => {
      const t = Math.min(1, (now - start) / duration);
      const eased = 1 - (1 - t) ** 3;
      setValue(end % 1 === 0 ? Math.round(end * eased) : Math.round(end * eased * 10) / 10);
      if (t < 1) frame = requestAnimationFrame(tick);
    };

    frame = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(frame);
  }, [target, duration, enabled]);

  return value;
}

function KpiCard({ label, value, suffix = "", loading, delay = 0 }) {
  const numeric = typeof value === "number" ? value : Number(String(value).replace(/[^\d.-]/g, ""));
  const isNumeric = Number.isFinite(numeric) && String(value).trim() !== "" && !String(value).includes("…");
  const animated = useCountUp(isNumeric ? numeric : 0, 650, !loading && isNumeric);
  const display = loading ? "…" : isNumeric ? `${animated}${suffix}` : value;

  return (
    <article className="kpi-card dashboard-kpi" style={{ animationDelay: `${delay}s` }}>
      <span className="text-sm text-slate-400">{label}</span>
      <strong className="text-3xl tabular-nums">{display}</strong>
    </article>
  );
}

function DashboardSkeleton() {
  return (
    <div className="dashboard-skeleton space-y-6" aria-hidden="true">
      <div className="dashboard-skel-hero" />
      <div className="grid gap-4 lg:grid-cols-[1.4fr_1fr]">
        <div className="grid gap-4 sm:grid-cols-3">
          {[0, 1, 2].map((i) => <div key={i} className="dashboard-skel-card" />)}
        </div>
        <div className="dashboard-skel-card dashboard-skel-tall" />
      </div>
      <div className="grid gap-4 xl:grid-cols-2">
        <div className="dashboard-skel-card dashboard-skel-tall" />
        <div className="dashboard-skel-card dashboard-skel-tall" />
      </div>
    </div>
  );
}

export default function DashboardPage() {
  const [dashboard, setDashboard] = useState(null);
  const [alerts, setAlerts] = useState([]);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let active = true;
    setLoading(true);
    setError("");

    api.get("/dashboard")
      .then((dashboardRes) => {
        if (!active) return;
        const data = dashboardRes.data || {};
        setDashboard(data);
        setAlerts(Array.isArray(data.expiration_alerts) ? data.expiration_alerts : []);
      })
      .catch((err) => {
        if (active) setError(err.response?.data?.error || err.message);
      })
      .finally(() => {
        if (active) setLoading(false);
      });

    return () => {
      active = false;
    };
  }, []);

  const summary = dashboard?.analytics_summary;
  const ready = !loading && !!dashboard;

  const kpiItems = useMemo(() => ([
    { label: "Items", value: dashboard?.total_items ?? 0, suffix: "" },
    { label: "Carbon Total", value: dashboard?.total_carbon ?? 0, suffix: " kg" },
    { label: "Use Soon", value: dashboard?.urgent_items ?? 0, suffix: "" },
  ]), [dashboard]);

  if (loading && !dashboard) {
    return (
      <div className="space-y-6">
        <DashboardSkeleton />
      </div>
    );
  }

  return (
    <div className={`space-y-6 dashboard-page ${ready ? "is-ready" : ""}`}>
      <ExpirationAlertBanner alerts={alerts} />

      <section className="glass overflow-hidden dashboard-hero lg:grid lg:grid-cols-[1.2fr_0.8fr]">
        <div className="p-6 lg:p-8">
          <p className="page-header">EcoTech overview</p>
          <h1 className="mt-2 text-3xl font-bold tracking-tight">Carbon footprint and food waste dashboard</h1>
          <p className="mt-3 max-w-2xl text-slate-300">
            Monitor pantry data, calorie goals, carbon totals, and live Gemini recommendations that help you cook before food expires.
          </p>
        </div>
        <div className="relative min-h-[220px] overflow-hidden bg-slate-800">
          <img
            src={dashboardImage}
            alt="EcoTech sustainable lifestyle"
            className="h-full w-full object-cover opacity-90 transition duration-700 hover:scale-[1.03]"
            loading="eager"
            decoding="async"
          />
          <div className="pointer-events-none absolute inset-0 bg-gradient-to-l from-transparent to-[rgba(8,18,32,0.35)]" />
        </div>
      </section>

      {error && <p className="text-sm text-red-300">{error}</p>}

      <section className="grid gap-4 lg:grid-cols-[1.4fr_1fr]">
        <div className="grid gap-4 sm:grid-cols-3">
          {kpiItems.map((item, index) => (
            <KpiCard
              key={item.label}
              label={item.label}
              value={item.value}
              suffix={item.suffix}
              loading={loading && !dashboard}
              delay={index * 0.05}
            />
          ))}
        </div>
        <EcoScoreCard
          compact
          score={summary?.eco_score ?? 0}
          level={summary?.performance_level}
          tone={summary?.score_tone}
          hint={summary?.score_hint}
          components={summary?.score_components}
          loading={loading && !summary}
        />
      </section>

      <section className="grid gap-4 xl:grid-cols-2">
        <CalorieDashboard
          consumed={dashboard?.calories_consumed_today ?? 0}
          goal={dashboard?.daily_calorie_goal ?? 0}
        />
        <GeminiInsightsPanel
          mode="tips"
          geminiReady={!!dashboard?.gemini_api}
          initialTips={dashboard?.recommendations}
          initialSource={dashboard?.recommendation_source || "rules"}
          initialMessage={dashboard?.recommendation_message || ""}
          initialModel={dashboard?.recommendation_model || ""}
          canGenerate={(dashboard?.total_items ?? 0) > 0}
          emptyHint="Add pantry items first, then refresh Gemini tips."
        />
      </section>

      <CarbonDashboard
        daily={dashboard?.daily_carbon}
        weekly={dashboard?.weekly_carbon}
        monthly={dashboard?.monthly_carbon}
      />

      <section className="glass p-5 dashboard-inventory">
        <div className="mb-4 flex items-center justify-between">
          <h2 className="text-xl font-bold">Recent Inventory</h2>
          <span className="text-sm text-slate-400">{dashboard?.recent_items?.length ?? 0} items</span>
        </div>
        <InventoryTable inventory={dashboard?.recent_items || []} compact />
      </section>
    </div>
  );
}
