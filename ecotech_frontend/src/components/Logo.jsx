export default function Logo({ large = false, centered = false }) {
  const size = large ? "text-5xl" : "text-xl";

  return (
    <div className={centered ? "text-center" : ""}>
      <div className={`font-bold tracking-tight ${size}`}>
        <span className="text-[var(--green-500)]">Eco</span>
        <span className="text-[var(--text-primary)]">Tech</span>
      </div>
    </div>
  );
}
