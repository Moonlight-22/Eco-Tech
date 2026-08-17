import { useEffect, useMemo, useState } from "react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Legend,
  Line,
  LineChart,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import {
  getAnalytics,
  getAnalyticsInsights,
  getMonthlyAnalytics,
  getWasteCategories,
  getWeeklyAnalytics,
} from "../services/api.jsx";
import EcoScoreCard from "./EcoScoreCard.jsx";

const kpiConfig = [
  ["total_food_added", "Total Food Added", "＋", ""],
  ["total_food_consumed", "Total Food Consumed", "✓", ""],
  ["total_food_expired", "Total Food Expired", "!", ""],
  ["waste_percentage", "Waste Percentage", "%", "%"],
  ["total_calories_consumed", "Calories Consumed", "kcal", ""],
  ["total_calories_wasted", "Calories Wasted", "△", ""],
  ["total_carbon_saved", "Carbon Saved", "CO₂", " kg"],
  ["total_carbon_wasted", "Carbon Wasted", "CO₂", " kg"],
];

const categoryColors = ["#52c957", "#f59e0b", "#60a5fa", "#f87171", "#a78bfa", "#94a3b8", "#fb7185"];
const CHART_ANIMATION = { isAnimationActive: true, animationDuration: 1400, animationEasing: "ease-out" };

const CHART_TOOLTIP_STYLE = {
  contentStyle: {
    background: "#0b1220",
    border: "1px solid rgba(148, 163, 184, 0.35)",
    borderRadius: "10px",
    color: "#f8fafc",
    boxShadow: "0 8px 24px rgba(0,0,0,0.35)",
  },
  labelStyle: { color: "#f8fafc", fontWeight: 600 },
  itemStyle: { color: "#e2e8f0" },
  wrapperStyle: { outline: "none" },
  cursor: { fill: "rgba(148, 163, 184, 0.08)" },
};

function StatCard({ icon, label, value, suffix }) {
  return (
    <article className="kpi-card">
      <span className="text-2xl">{icon}</span>
      <p className="text-sm text-slate-400">{label}</p>
      <strong className="text-3xl">{value ?? 0}{suffix}</strong>
    </article>
  );
}

function insightMeta(text = "") {
  const lower = text.toLowerCase();
  if (lower.includes("wasted category") || lower.includes("most wasted")) {
    return { label: "Waste focus", tone: "waste", icon: "!" };
  }
  if (lower.includes("co₂") || lower.includes("co2") || lower.includes("emission") || lower.includes("prevented")) {
    return { label: "Carbon saved", tone: "carbon", icon: "CO₂" };
  }
  if (lower.includes("improved") || lower.includes("decreased") || lower.includes("increased") || lower.includes("score")) {
    return { label: "Trend", tone: "trend", icon: "↗" };
  }
  return { label: "Tip", tone: "tip", icon: "i" };
}

function AnalyticsInsightsPanel({ insights, loading }) {
  const [active, setActive] = useState(0);
  const list = Array.isArray(insights) ? insights : [];

  useEffect(() => {
    if (list.length <= 1) return undefined;
    const timer = window.setInterval(() => {
      setActive((index) => (index + 1) % list.length);
    }, 4200);
    return () => window.clearInterval(timer);
  }, [list.length]);

  useEffect(() => {
    setActive(0);
  }, [list.join("|")]);

  return (
    <article className="analytics-insights-panel glass">
      <div className="flex items-center justify-between gap-3">
        <div>
          <p className="page-header mb-0">Live insights</p>
          <h2 className="mt-1 text-lg font-semibold text-slate-100">From your pantry activity</h2>
        </div>
       
      </div>

      {loading && !list.length ? (
        <div className="mt-4 space-y-2">
          {[0, 1, 2].map((i) => (
            <div key={i} className="analytics-insight-skeleton" style={{ animationDelay: `${i * 0.1}s` }} />
          ))}
        </div>
      ) : list.length === 0 ? (
        <p className="mt-4 text-sm text-slate-400">
          Track consumed and expired foods to unlock live sustainability tips.
        </p>
      ) : (
        <ul className="analytics-insight-list">
          {list.map((text, index) => {
            const meta = insightMeta(text);
            const isActive = index === active;
            return (
              <li key={text}>
                <button
                  type="button"
                  className={`analytics-insight-card tone-${meta.tone} ${isActive ? "is-active" : ""}`}
                  onClick={() => setActive(index)}
                  style={{ animationDelay: `${index * 0.07}s` }}
                >
                  <span className="analytics-insight-icon" aria-hidden="true">{meta.icon}</span>
                  <div className="min-w-0 flex-1 text-left">
                    <p className="analytics-insight-label">{meta.label}</p>
                    <p className="analytics-insight-text">{text}</p>
                  </div>
                </button>
              </li>
            );
          })}
        </ul>
      )}
    </article>
  );
}

export default function AnalyticsView() {
  const [summary, setSummary] = useState(null);
  const [weekly, setWeekly] = useState([]);
  const [monthly, setMonthly] = useState([]);
  const [categories, setCategories] = useState([]);
  const [insights, setInsights] = useState([]);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let active = true;
    setLoading(true);
    Promise.all([
      getAnalytics(),
      getWeeklyAnalytics(),
      getMonthlyAnalytics(),
      getWasteCategories(),
      getAnalyticsInsights(),
    ])
      .then(([summaryRes, weeklyRes, monthlyRes, categoryRes, insightsRes]) => {
        if (!active) return;
        setSummary(summaryRes.data);
        setWeekly(weeklyRes.data);
        setMonthly(monthlyRes.data);
        setCategories(categoryRes.data);
        setInsights(insightsRes.data.insights || []);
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

  const pieData = useMemo(
    () =>
      categories
        .filter((row) => Number(row.count) > 0)
        .map((row) => ({ name: row.category, value: Number(row.count) })),
    [categories],
  );

  return (
    <section className="space-y-6">
      <div>
        <p className="page-header">Sustainability analytics</p>
        <h1 className="text-3xl font-bold">Eco Tech impact intelligence</h1>
        <p className="mt-2 max-w-3xl text-slate-300">
          Food waste, calories, carbon outcomes, and household progress in one command center.
        </p>
      </div>

      <div className="grid gap-4 xl:grid-cols-[2fr_3fr]">
        <EcoScoreCard
          score={summary?.eco_score ?? 0}
          level={summary?.performance_level}
          tone={summary?.score_tone}
          hint={summary?.score_hint}
          components={summary?.score_components}
          loading={loading && !summary}
        />
        <AnalyticsInsightsPanel insights={insights} loading={loading} />
      </div>

      {error && <p className="text-sm text-red-300">{error}</p>}

      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        {kpiConfig.map(([key, label, icon, suffix]) => (
          <StatCard key={key} icon={icon} label={label} value={summary?.[key]} suffix={suffix} />
        ))}
      </div>

      <div className="grid gap-4 xl:grid-cols-2">
        <article className="glass chart-panel-animate p-5">
          <div className="mb-4 flex items-center justify-between">
            <h2 className="text-xl font-bold">Weekly Food Waste</h2>
            <span className="text-sm text-slate-400">Consumed vs Expired (last 4 weeks)</span>
          </div>
          {!Array.isArray(weekly) || weekly.length === 0 ? (
            <p className="py-16 text-center text-sm text-slate-400">No weekly data yet.</p>
          ) : weekly.every((row) => !row.consumed && !row.expired) ? (
            <p className="py-16 text-center text-sm text-slate-400">
              Mark items as Consumed or Expired in Inventory to populate this chart.
            </p>
          ) : (
            <ResponsiveContainer width="100%" height={300}>
              <BarChart data={weekly} margin={{ top: 8, right: 8, left: 0, bottom: 8 }}>
                <CartesianGrid stroke="rgba(255,255,255,0.08)" />
                <XAxis dataKey="week" stroke="#cbd5e1" tick={{ fill: "#cbd5e1", fontSize: 11 }} interval={0} angle={-15} textAnchor="end" height={50} />
                <YAxis stroke="#cbd5e1" tick={{ fill: "#cbd5e1" }} allowDecimals={false} />
                <Tooltip {...CHART_TOOLTIP_STYLE} />
                <Legend wrapperStyle={{ color: "#cbd5e1", fontSize: "12px" }} />
                <Bar
                  dataKey="consumed"
                  name="Consumed"
                  fill="#52c957"
                  radius={[10, 10, 0, 0]}
                  animationBegin={0}
                  animationDuration={1400}
                  animationEasing="ease-out"
                  isAnimationActive
                />
                <Bar
                  dataKey="expired"
                  name="Expired"
                  fill="#f59e0b"
                  radius={[10, 10, 0, 0]}
                  animationBegin={200}
                  animationDuration={1400}
                  animationEasing="ease-out"
                  isAnimationActive
                />
              </BarChart>
            </ResponsiveContainer>
          )}
        </article>

        <article className="glass chart-panel-animate chart-panel-animate-delay p-5">
          <div className="mb-4 flex items-center justify-between">
            <h2 className="text-xl font-bold">Monthly Carbon Impact</h2>
            <span className="text-sm text-slate-400">kg CO₂e</span>
          </div>
          <ResponsiveContainer width="100%" height={300}>
            <LineChart data={monthly}>
              <CartesianGrid stroke="rgba(255,255,255,0.08)" />
              <XAxis dataKey="month" stroke="#cbd5e1" />
              <YAxis stroke="#cbd5e1" />
              <Tooltip {...CHART_TOOLTIP_STYLE} />
              <Line
                dataKey="carbon_saved"
                stroke="#52c957"
                strokeWidth={3}
                dot={{ r: 5, fill: "#52c957" }}
                activeDot={{ r: 7 }}
                {...CHART_ANIMATION}
              />
              <Line
                dataKey="carbon_wasted"
                stroke="#28632b"
                strokeWidth={3}
                dot={{ r: 5, fill: "#28632b" }}
                activeDot={{ r: 7 }}
                animationBegin={300}
                animationDuration={1400}
                animationEasing="ease-out"
                isAnimationActive
              />
            </LineChart>
          </ResponsiveContainer>
        </article>

        <article className="glass p-5 xl:col-span-2">
          <div className="mb-4 flex items-center justify-between">
            <h2 className="text-xl font-bold">Waste Categories</h2>
            <span className="text-sm text-slate-400">Expired items only</span>
          </div>
          {pieData.length === 0 ? (
            <p className="py-16 text-center text-sm text-slate-400">
              No expired food yet — waste categories will appear here when items expire.
            </p>
          ) : (
            <ResponsiveContainer width="100%" height={320}>
              <PieChart>
                <Pie
                  data={pieData}
                  dataKey="value"
                  nameKey="name"
                  cx="50%"
                  cy="46%"
                  outerRadius={100}
                  label={({ name, value, percent }) =>
                    `${name} ${value} (${Math.round(percent * 100)}%)`
                  }
                  labelLine={{ stroke: "#94a3b8", strokeWidth: 1 }}
                  {...CHART_ANIMATION}
                >
                  {pieData.map((entry, index) => (
                    <Cell key={entry.name} fill={categoryColors[index % categoryColors.length]} />
                  ))}
                </Pie>
                <Tooltip
                  {...CHART_TOOLTIP_STYLE}
                  formatter={(value, name) => [`${value} expired`, name]}
                />
                <Legend
                  verticalAlign="bottom"
                  height={36}
                  wrapperStyle={{ color: "#cbd5e1", fontSize: "12px" }}
                />
              </PieChart>
            </ResponsiveContainer>
          )}
        </article>
      </div>
    </section>
  );
}
