import { Link } from "react-router-dom";
import Logo from "../components/Logo.jsx";

export default function StartPage() {
  return (
    <main className="grid min-h-screen lg:grid-cols-2">
      <section className="split-image" aria-label="EcoTech background" />

      <section className="split-panel">
        <Logo large centered />
        <p className="mt-6 max-w-md text-base leading-relaxed text-[var(--text-muted)]">
          Track your carbon footprint and start your journey toward a zero-waste lifestyle today.
        </p>
        <Link to="/login" className="primary-button mt-10 px-10 py-3.5 text-base">
          Start Tracking
        </Link>
      </section>
    </main>
  );
}
