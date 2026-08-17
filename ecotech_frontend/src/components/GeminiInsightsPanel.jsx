import { useEffect, useState } from "react";
import { getAiRecipes, getAiRecommendations } from "../services/api.jsx";

const EMPTY_TIPS = [];

const TYPE_META = {
  waste: { label: "Waste focus", tone: "waste", icon: "!" },
  carbon: { label: "Carbon saved", tone: "carbon", icon: "CO₂" },
  storage: { label: "Storage", tone: "tip", icon: "▣" },
  habit: { label: "Habit", tone: "tip", icon: "i" },
  gemini: { label: "AI tip", tone: "trend", icon: "✦" },
  gemini_recipe: { label: "Recipe", tone: "trend", icon: "✦" },
  tip: { label: "Tip", tone: "tip", icon: "i" },
  trend: { label: "Trend", tone: "trend", icon: "↗" },
};

function typeMeta(type) {
  return TYPE_META[type] || TYPE_META.tip;
}

function tipsSignature(tips) {
  if (!Array.isArray(tips) || tips.length === 0) return "";
  return tips.map((t) => `${t?.title || ""}|${t?.body || ""}|${t?.type || ""}`).join(";;");
}

/**
 * Gemini / AI insights — matches Live Insights visual language.
 * mode: "tips" -> /ai/recommendations  |  "recipes" -> /ai/recipes
 */
export default function GeminiInsightsPanel({
  mode = "tips",
  geminiReady = false,
  initialTips,
  initialSource = "rules",
  initialMessage = "",
  initialModel = "",
  canGenerate = true,
  emptyHint = "Add inventory items to unlock AI insights.",
}) {
  const seededTips = Array.isArray(initialTips) ? initialTips : EMPTY_TIPS;
  const [tips, setTips] = useState(seededTips);
  const [recipes, setRecipes] = useState([]);
  const [source, setSource] = useState(initialSource);
  const [message, setMessage] = useState(initialMessage);
  const [model, setModel] = useState(initialModel);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [pulse, setPulse] = useState(0);
  const [active, setActive] = useState(0);
  const [userPinned, setUserPinned] = useState(false);

  useEffect(() => {
    const nextTips = Array.isArray(initialTips) ? initialTips : EMPTY_TIPS;
    const nextSource = initialSource || "rules";
    const nextMessage = initialMessage || "";
    const nextModel = initialModel || "";

    setTips((prev) => (tipsSignature(prev) === tipsSignature(nextTips) ? prev : nextTips));
    setSource((prev) => (prev === nextSource ? prev : nextSource));
    setMessage((prev) => (prev === nextMessage ? prev : nextMessage));
    setModel((prev) => (prev === nextModel ? prev : nextModel));
  }, [initialTips, initialSource, initialMessage, initialModel]);

  const tipCount = tips.length;
  const recipeCount = recipes.length;
  const rotateCount = mode === "recipes" ? 0 : tipCount;

  // Auto-rotate tips only — never rotate recipes while the user is reading steps
  useEffect(() => {
    if (mode === "recipes" || userPinned || rotateCount <= 1) return undefined;
    const timer = window.setInterval(() => {
      setActive((index) => (index + 1) % rotateCount);
    }, 4200);
    return () => window.clearInterval(timer);
  }, [mode, rotateCount, pulse, userPinned]);

  useEffect(() => {
    setActive(mode === "recipes" ? -1 : 0);
    setUserPinned(false);
  }, [pulse, tipCount, recipeCount, mode]);

  const selectItem = (index) => {
    setUserPinned(true);
    setActive((current) => (current === index && mode === "recipes" ? -1 : index));
  };
  const refresh = async () => {
    if (!canGenerate) {
      setError(emptyHint);
      return;
    }
    setLoading(true);
    setError("");
    try {
      const res = mode === "recipes"
        ? await getAiRecipes(true)
        : await getAiRecommendations(true);
      const data = res.data || {};
      setTips(data.recommendations || EMPTY_TIPS);
      setRecipes(data.recipes || []);
      setSource(data.source || "rules");
      setMessage(data.message || "");
      setModel(data.model || "");
      setPulse((n) => n + 1);
    } catch (err) {
      setError(err.response?.data?.error || err.message || "AI request failed");
    } finally {
      setLoading(false);
    }
  };

  const sourceLabel =
    source === "gemini"
      ? "Live Gemini"
      : source === "rules_fallback"
        ? "Fallback"
        : "Smart rules";

  const subtitle =
    mode === "recipes"
      ? "Cook with what you already have"
      : "From Gemini and your pantry activity";

  return (
    <article className="analytics-insights-panel glass ai-insights-panel">
      <div className="flex items-start justify-between gap-3">
        <div className="min-w-0">
          <p className="page-header mb-0">
            {mode === "recipes" ? "AI recipes" : "AI recommendations"}
          </p>
          <h2 className="mt-1 text-lg font-semibold text-slate-100">{subtitle}</h2>
        </div>

        <div className="flex shrink-0 flex-wrap items-center justify-end gap-2">
          <span className="analytics-insight-live-pill">
            {geminiReady || source === "gemini" ? sourceLabel : "Rules"}
          </span>
          <button
            type="button"
            className="analytics-insight-action"
            disabled={loading || !canGenerate}
            onClick={refresh}
          >
            {loading ? "Thinking…" : mode === "recipes" ? "Generate" : "Refresh"}
          </button>
        </div>
      </div>

      {loading ? (
        <div className="mt-4 space-y-2" aria-hidden="true">
          {[0, 1, 2].map((i) => (
            <div key={i} className="analytics-insight-skeleton" style={{ animationDelay: `${i * 0.1}s` }} />
          ))}
        </div>
      ) : mode === "recipes" && recipes.length > 0 ? (
        <ul key={`recipes-${pulse}`} className="analytics-insight-list">
          {recipes.map((recipe, index) => {
            const isActive = index === active;
            const body = [
              recipe.uses?.length ? `Uses: ${recipe.uses.slice(0, 4).join(", ")}` : null,
              recipe.waste_tip || recipe.steps?.[0] || null,
            ]
              .filter(Boolean)
              .join(" · ");

            return (
              <li key={`${recipe.title}-${index}`}>
                <button
                  type="button"
                  className={`analytics-insight-card tone-trend ${isActive ? "is-active" : ""}`}
                  onClick={() => selectItem(index)}
                  style={{ animationDelay: `${index * 0.07}s` }}
                >
                  <span className="analytics-insight-icon" aria-hidden="true">✦</span>
                  <div className="min-w-0 flex-1 text-left">
                    <p className="analytics-insight-label">Recipe</p>
                    <p className="analytics-insight-text">
                      <strong className="font-semibold text-slate-50">{recipe.title}</strong>
                      {body ? ` — ${body}` : ""}
                    </p>
                    {isActive && recipe.steps?.length > 0 && (
                      <ol className="analytics-insight-steps">
                        {recipe.steps.slice(0, 4).map((step, stepIndex) => (
                          <li key={step}>
                            <span>{stepIndex + 1}.</span> {step}
                          </li>
                        ))}
                      </ol>
                    )}
                  </div>
                </button>
              </li>
            );
          })}
        </ul>
      ) : tips.length === 0 ? (
        <p className="mt-4 text-sm text-slate-400">
          {canGenerate ? "No tips yet — click refresh to generate." : emptyHint}
        </p>
      ) : (
        <ul key={`tips-${pulse}`} className="analytics-insight-list">
          {tips.map((item, index) => {
            const meta = typeMeta(item.type);
            const isActive = index === active;
            const text = [item.title, item.body].filter(Boolean).join(" — ");
            return (
              <li key={`${item.title}-${item.body}-${index}`}>
                <button
                  type="button"
                  className={`analytics-insight-card tone-${meta.tone} ${isActive ? "is-active" : ""}`}
                  onClick={() => selectItem(index)}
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

      {(message || error || (model && source === "gemini") || !geminiReady) && (
        <footer className="analytics-insight-footer">
          {error && <p className="text-xs text-red-300">{error}</p>}
          {!error && message && <p className="text-xs text-amber-200/90">{message}</p>}
          {model && source === "gemini" && (
            <p className="text-[11px] text-slate-500">Model: {model}</p>
          )}
          {!geminiReady && (
            <p className="text-xs text-slate-500">
              Set <code className="text-slate-300">GEMINI_API_KEY</code> for live AI.
            </p>
          )}
        </footer>
      )}
    </article>
  );
}
