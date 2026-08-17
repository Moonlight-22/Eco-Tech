export default function NumberStepper({
  label,
  value,
  onChange,
  step = 1,
  min,
  max,
}) {
  return (
    <label className="profile-field">
      <span>{label}</span>
      <input
        type="number"
        step={step}
        min={min}
        max={max}
        className="dark-input"
        value={value}
        onChange={(event) => onChange(event.target.value)}
      />
    </label>
  );
}
