import { useMemo, useState } from "react";
import MapView, { type Selection } from "./MapView";
import {
  COUNTRIES, COUNTRY_CODES, formatDate, useApi,
  type Country, type DataCenter, type DataCenters, type Grid, type Grids, type PowerLines, type Status,
} from "../api";

const STATUSES: { value: Status; label: string }[] = [
  { value: "operating", label: "Operating or built" },
  { value: "construction", label: "Under construction" },
  { value: "planned", label: "Planned" },
  { value: "stopped", label: "Paused or cancelled" },
];

export default function MapSection() {
  const dataCenters = useApi<DataCenters>("data-centers");
  const grids = useApi<Grids>("grids");
  const powerLines = useApi<PowerLines>("power-lines");

  const [focus, setFocus] = useState<Country | "world">("world");
  const [statuses, setStatuses] = useState<Status[]>(["operating", "construction", "planned"]);
  const [showGrids, setShowGrids] = useState(true);
  const [showLines, setShowLines] = useState(true);
  const [selection, setSelection] = useState<Selection | null>(null);

  const counts = useMemo(() => {
    const result: Record<Status, number> = { operating: 0, construction: 0, planned: 0, stopped: 0 };
    for (const { properties } of dataCenters.data?.features ?? []) {
      if (focus === "world" || properties.country === focus) result[properties.status] += 1;
    }
    return result;
  }, [dataCenters.data, focus]);

  const toggleStatus = (status: Status) =>
    setStatuses((current) =>
      current.includes(status) ? current.filter((s) => s !== status) : [...current, status],
    );

  const dataCenter = selection?.kind === "dataCenter"
    ? dataCenters.data?.features.find((f) => f.properties.id === selection.id)?.properties
    : undefined;
  const grid = selection?.kind === "grid"
    ? grids.data?.features.find((f) => f.properties.slug === selection.slug)?.properties
    : undefined;

  const noLines = powerLines.data?.features.length === 0;

  return (
    <section id="map" aria-labelledby="map-title">
      <h2 id="map-title">Where they are and what powers them</h2>

      <div className="buttons" role="group" aria-label="Choose a country">
        <button aria-pressed={focus === "world"} onClick={() => setFocus("world")}>All three</button>
        {COUNTRY_CODES.map((code) => (
          <button key={code} aria-pressed={focus === code} onClick={() => setFocus(code)}>
            {COUNTRIES[code]}
          </button>
        ))}
      </div>

      <div className="MapSection-layout">
        <MapView
          dataCenters={dataCenters.data}
          grids={grids.data}
          powerLines={powerLines.data}
          statuses={statuses}
          showGrids={showGrids}
          showLines={showLines}
          focus={focus}
          onSelect={setSelection}
        />

        <aside className="MapSection-panel">
          <fieldset>
            <legend>Data centers</legend>
            {STATUSES.map(({ value, label }) => (
              <label key={value}>
                <input type="checkbox" checked={statuses.includes(value)} onChange={() => toggleStatus(value)} />
                <span className={`MapSection-dot MapSection-dot--${value}`} aria-hidden="true" />
                {label}
                <span className="MapSection-count">{dataCenters.data ? counts[value] : ""}</span>
              </label>
            ))}
          </fieldset>
          <fieldset>
            <legend>Power</legend>
            <label>
              <input type="checkbox" checked={showGrids} onChange={(e) => setShowGrids(e.target.checked)} />
              Power grids
            </label>
            <label>
              <input
                type="checkbox"
                checked={showLines && !noLines}
                disabled={noLines}
                onChange={(e) => setShowLines(e.target.checked)}
              />
              High-voltage lines
            </label>
            {noLines && <p className="note">Power lines have not been downloaded yet.</p>}
          </fieldset>

          <div className="MapSection-details" aria-live="polite">
            {dataCenters.failed || grids.failed || powerLines.failed ? (
              <p>Some map data could not load. Check that the Django server is running, then reload.</p>
            ) : dataCenter ? (
              <DataCenterDetails site={dataCenter} />
            ) : grid ? (
              <GridDetails grid={grid} />
            ) : (
              <p>Click a dot or a shaded grid to read about it.</p>
            )}
          </div>
        </aside>
      </div>

      <p className="note">
        This is a sample of publicly documented projects, not every data center. Large campuses can have
        several dots. Grid areas follow state and national borders, so their edges are approximate.
      </p>
    </section>
  );
}

function DataCenterDetails({ site }: { site: DataCenter }) {
  return (
    <>
      <h3>{site.name}</h3>
      <dl>
        <dt>Status</dt>
        <dd className="MapSection-status">{site.statusDetail}, as of {formatDate(site.statusAsOf)}</dd>
        {site.operator && (<><dt>Company</dt><dd>{site.operator}</dd></>)}
        <dt>Power</dt>
        <dd>{site.powerMw === null ? "Not reported" : `${site.powerMw.toLocaleString("en-US")} MW (${site.powerNote})`}</dd>
      </dl>
      {site.approximate && <p className="note">This dot marks the general area, not the exact site.</p>}
      {site.sourceUrl && <a href={site.sourceUrl} target="_blank" rel="noreferrer">See the source</a>}
    </>
  );
}

function GridDetails({ grid }: { grid: Grid }) {
  return (
    <>
      <h3>{grid.name}</h3>
      <p>{grid.description}</p>
      <dl>
        <dt>Run by</dt>
        <dd>{grid.operators}</dd>
      </dl>
    </>
  );
}
