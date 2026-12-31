import { COUNTRIES, COUNTRY_CODES, formatDate, useApi, type Regulation } from "../api";

const TOPICS = [
  { value: "cost", label: "Who pays for power" },
  { value: "grid", label: "Connecting to the grid" },
  { value: "planning", label: "Planning and pauses" },
  { value: "environment", label: "Energy, water and climate" },
  { value: "security", label: "Security and resilience" },
];

export default function RegulationSection() {
  const { data, failed } = useApi<{ regulations: Regulation[] }>("regulations");
  const regulations = data?.regulations ?? [];
  const lastChecked = regulations.map((r) => r.lastChecked).sort()[0];

  return (
    <section id="rules" aria-labelledby="rules-title">
      <h2 id="rules-title">How the rules compare</h2>
      {failed && <p>The rules could not load. Check that the Django server is running, then reload.</p>}
      {data && (
        <>
          <table className="RegulationSection-table">
            <thead>
              <tr>
                <th scope="col">Topic</th>
                {COUNTRY_CODES.map((code) => <th key={code} scope="col">{COUNTRIES[code]}</th>)}
              </tr>
            </thead>
            <tbody>
              {TOPICS.map((topic) => (
                <tr key={topic.value}>
                  <th scope="row">{topic.label}</th>
                  {COUNTRY_CODES.map((code) => {
                    const cell = regulations.filter((r) => r.topic === topic.value && r.country === code);
                    return (
                      <td key={code} className="RegulationSection-cell" data-country={COUNTRIES[code]}>
                        {cell.length === 0 && <p className="note">Nothing in this list yet</p>}
                        {cell.map((rule) => <Rule key={rule.slug} rule={rule} />)}
                      </td>
                    );
                  })}
                </tr>
              ))}
            </tbody>
          </table>
          <p className="note">
            A selection of major rules, not a complete list or legal advice.
            {lastChecked && ` Last checked ${formatDate(lastChecked)}.`}
          </p>
        </>
      )}
    </section>
  );
}

function Rule({ rule }: { rule: Regulation }) {
  return (
    <article className="RegulationSection-rule">
      <h3>{rule.title}</h3>
      <p className={`RegulationSection-status RegulationSection-status--${rule.status}`}>{rule.statusLabel}</p>
      <p>{rule.summary}</p>
      <p className="note">
        {rule.appliesTo}. {rule.date}.{" "}
        <a href={rule.sourceUrl} target="_blank" rel="noreferrer">{rule.sourceName}</a>
      </p>
    </article>
  );
}
