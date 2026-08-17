import Logo from "./Logo";

export default function StartScreen({ onStart }) {
  return (
    <main className="start-screen">
      <section className="start-photo" aria-label="EcoTech forest background" />
      <section className="start-copy">
        <div className="start-copy-inner">
          <Logo large />
          <p>Track your carbon footprint and Start your journey toward a zero-waste lifestyle today.</p>
          <button className="green-button" onClick={onStart}>Start Tracking</button>
        </div>
        <span className="site-url">www.ecotech.com</span>
      </section>
    </main>
  );
}
