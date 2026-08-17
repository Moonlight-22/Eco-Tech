export default function CalorieDashboard({ consumed, goal }) {
  const safeGoal = goal || 1;
  const percent = Math.min(100, Math.round((consumed / safeGoal) * 100));

  return (
    <article className="glass p-5">
      <p className="page-header">Calorie Dashboard</p>
      <h3 className="mt-2 text-3xl font-bold">{consumed} / {goal || "—"} kcal</h3>
      <p className="mt-1 text-sm text-slate-400">Consumed today vs daily goal</p>
      <div className="progress-track">
        <div className="progress-fill" style={{ width: `${percent}%` }} />
      </div>
    </article>
  );
}
