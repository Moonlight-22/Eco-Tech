import { useEffect, useState } from "react";
import NumberStepper from "./NumberStepper.jsx";
import { calculateBmr, updateProfile } from "../services/api.jsx";

const activityLevels = [
  { value: "sedentary", label: "Sedentary" },
  { value: "lightly_active", label: "Lightly Active" },
  { value: "moderately_active", label: "Moderately Active" },
  { value: "very_active", label: "Very Active" },
  { value: "extra_active", label: "Extra Active" },
];

export default function ProfileCard({ profile, onUpdated }) {
  const [form, setForm] = useState({
    age: profile?.age ?? "",
    gender: profile?.gender ?? "male",
    weight_kg: profile?.weight_kg ?? "",
    height_cm: profile?.height_cm ?? "",
    activity_level: profile?.activity_level ?? "moderately_active",
  });
  const [message, setMessage] = useState("");
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    if (!profile) return;
    setForm({
      age: profile.age ?? "",
      gender: profile.gender ?? "male",
      weight_kg: profile.weight_kg ?? "",
      height_cm: profile.height_cm ?? "",
      activity_level: profile.activity_level ?? "moderately_active",
    });
  }, [profile]);

  const save = async (event) => {
    event.preventDefault();
    setLoading(true);
    setMessage("");
    try {
      await updateProfile(form);
      const bmr = await calculateBmr(form);
      setMessage(`Daily calorie goal updated to ${bmr.data.daily_calorie_goal} kcal`);
      onUpdated?.();
    } catch (error) {
      setMessage(error.response?.data?.error || error.message);
    } finally {
      setLoading(false);
    }
  };

  return (
    <article className="panel p-4">
      <p className="page-header">Calorie Management</p>
      <h3 className="mt-1 text-base font-semibold text-white">BMR & Calorie Target</h3>
      <form className="mt-4 grid gap-3 md:grid-cols-2" onSubmit={save}>
        <NumberStepper
          label="Age"
          value={form.age}
          onChange={(value) => setForm({ ...form, age: value })}
          step={1}
          min={1}
          max={120}
        />
        <label className="profile-field">
          <span>Gender</span>
          <select className="dark-select" value={form.gender} onChange={(e) => setForm({ ...form, gender: e.target.value })}>
            <option value="male">Male</option>
            <option value="female">Female</option>
          </select>
        </label>
        <NumberStepper
          label="Weight (kg)"
          value={form.weight_kg}
          onChange={(value) => setForm({ ...form, weight_kg: value })}
          step={0.1}
          min={1}
          decimals={1}
        />
        <NumberStepper
          label="Height (cm)"
          value={form.height_cm}
          onChange={(value) => setForm({ ...form, height_cm: value })}
          step={0.1}
          min={1}
          decimals={1}
        />
        <label className="profile-field md:col-span-2">
          <span>Activity Level</span>
          <select className="dark-select" value={form.activity_level} onChange={(e) => setForm({ ...form, activity_level: e.target.value })}>
            {activityLevels.map((level) => (
              <option key={level.value} value={level.value}>{level.label}</option>
            ))}
          </select>
        </label>
        {message && <p className="md:col-span-2 text-xs text-[#52c957]">{message}</p>}
        <button type="submit" className="primary-button md:col-span-2 text-sm" disabled={loading}>
          {loading ? "Calculating..." : "Calculate BMR & Save Goal"}
        </button>
      </form>
      {profile?.daily_calorie_goal && (
        <p className="mt-3 text-xs text-slate-400">Current daily goal: {profile.daily_calorie_goal} kcal</p>
      )}
    </article>
  );
}
