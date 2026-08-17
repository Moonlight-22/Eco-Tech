export default function CarbonDashboard({ daily, weekly, monthly }) {

  const cards = [

    { label: "Daily Carbon", value: daily, unit: "kg CO₂e" },

    { label: "Weekly Carbon", value: weekly, unit: "kg CO₂e" },

    { label: "Monthly Carbon", value: monthly, unit: "kg CO₂e" },

  ];



  return (

    <section className="grid gap-4 md:grid-cols-3">

      {cards.map((card) => (

        <article key={card.label} className="glass p-5">

          <p className="page-header">{card.label}</p>

          <h3 className="mt-2 text-3xl font-bold">{card.value ?? 0}</h3>

          <p className="text-sm text-slate-400">{card.unit}</p>

        </article>

      ))}

    </section>

  );

}


