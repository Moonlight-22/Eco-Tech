import { useEffect, useMemo, useState } from "react";

const TONE_COLORS = {
  excellent: { ring: "#52c957", soft: "rgba(82, 201, 87, 0.18)", label: "#86efac" },
  good: { ring: "#34d399", soft: "rgba(52, 211, 153, 0.16)", label: "#6ee7b7" },
  average: { ring: "#fbbf24", soft: "rgba(251, 191, 36, 0.14)", label: "#fcd34d" },
  low: { ring: "#f87171", soft: "rgba(248, 113, 113, 0.14)", label: "#fca5a5" },
};

function useAnimatedNumber(target, duration = 900) {
  const [value, setValue] = useState(0);

  useEffect(() => {
    const end = Number.isFinite(Number(target)) ? Number(target) : 0;
    let frame = 0;
    const start = performance.now();
    const from = 0;

    const tick = (now) => {
      const t = Math.min(1, (now - start) / duration);
      const eased = 1 - Math.pow(1 - t, 3);
      setValue(Math.round(from + (end - from) * eased));
      if (t < 1) frame = requestAnimationFrame(tick);
    };

    frame = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(frame);
  }, [target, duration]);

  return value;
}

/**
 * Modern Eco Score gauge — driven by backend analytics_summary fields:
 * eco_score, performance_level, score_tone, score_hint, score_components
 */
export default function EcoScoreCard({
  score = 0,
  level = "Average",
  tone,
  hint,
  components,
  loading = false,
  compact = false,
}) {
  const safeScore = Math.max(0, Math.min(100, Number(score) || 0));
  const animated = useAnimatedNumber(loading ? 0 : safeScore, 1000);
  const resolvedTone = tone || (
    safeScore >= 80 ? "excellent" : safeScore >= 65 ? "good" : safeScore >= 45 ? "average" : "low"
  );
  const colors = TONE_COLORS[resolvedTone] || TONE_COLORS.average;

  const size = compact ? 112 : 148;
  const stroke = compact ? 9 : 11;
  const radius = (size - stroke) / 2;
  const circumference = 2 * Math.PI * radius;
  const offset = circumference * (1 - animated / 100);

  const parts = useMemo(() => components || {}, [components]);

  return (
    <article className={`eco-score-card ${compact ? "eco-score-card-compact" : ""}`}>
      <div className="eco-score-glow" style={{ background: colors.soft }} aria-hidden="true" />

      <div className="eco-score-top">
        <p className="page-header mb-0">Eco Score</p>
        <span className="eco-score-live">Live</span>
      </div>

      <div className="eco-score-body">
        <div className="eco-score-ring-wrap" style={{ width: size, height: size }}>
          <svg width={size} height={size} viewBox={`0 0 ${size} ${size}`} className="eco-score-svg">
            <circle
              cx={size / 2}
              cy={size / 2}
              r={radius}
              fill="none"
              stroke="rgba(148, 163, 184, 0.18)"
              strokeWidth={stroke}
            />
            <circle
              cx={size / 2}
              cy={size / 2}
              r={radius}
              fill="none"
              stroke={colors.ring}
              strokeWidth={stroke}
              strokeLinecap="round"
              strokeDasharray={circumference}
              strokeDashoffset={offset}
              className="eco-score-progress"
              transform={`rotate(-90 ${size / 2} ${size / 2})`}
            />
          </svg>
          <div className="eco-score-center">
            {loading ? (
              <span className="eco-score-loading">…</span>
            ) : (
              <>
                <strong className="eco-score-value" style={{ color: colors.ring }}>
                  {animated}
                </strong>
                <span className="eco-score-max">/100</span>
              </>
            )}
          </div>
        </div>

        <div className="eco-score-meta">
          <em className="eco-score-level" style={{ color: colors.label }}>
            {level || "Average"}
          </em>
          <p className="eco-score-hint">
            {hint || "Score rises when you consume food and falls when items expire."}
          </p>

          {!compact && (
            <div className="eco-score-breakdown">
              <div className="eco-score-stat">
                <span>Consumed</span>
                <strong className="text-green-400">+{parts.consumed_bonus ?? 0}</strong>
              </div>
              <div className="eco-score-stat">
                <span>Expired</span>
                <strong className="text-amber-300">−{parts.expired_penalty ?? 0}</strong>
              </div>
            </div>
          )}
        </div>
      </div>
    </article>
  );
}
