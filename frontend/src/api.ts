import { useEffect, useState } from "react";
import type { FeatureCollection, LineString, MultiPolygon, Point, Polygon } from "geojson";

export type Country = "US" | "UK" | "AU";
export type Status = "operating" | "construction" | "planned" | "stopped";

export type DataCenter = {
  id: number;
  name: string;
  country: Country;
  approximate: boolean;
  status: Status;
  statusDetail: string;
  statusAsOf: string;
  operator: string;
  powerMw: number | null;
  powerNote: string;
  sourceUrl: string;
};

export type Grid = {
  slug: string;
  name: string;
  country: Country;
  operators: string;
  description: string;
};

export type Regulation = {
  slug: string;
  title: string;
  country: Country;
  appliesTo: string;
  topic: string;
  status: string;
  statusLabel: string;
  date: string;
  summary: string;
  sourceName: string;
  sourceUrl: string;
  lastChecked: string;
};

export type Article = {
  url: string;
  title: string;
  outlet: string;
  outletCountry: Country;
  seenAt: string;
};

export type DataCenters = FeatureCollection<Point, DataCenter>;
export type Grids = FeatureCollection<Polygon | MultiPolygon, Grid>;
export type PowerLines = FeatureCollection<LineString, { country: Country; voltageKv: number }>;

export const COUNTRIES: Record<Country, string> = {
  US: "United States",
  UK: "United Kingdom",
  AU: "Australia",
};

export const COUNTRY_CODES = Object.keys(COUNTRIES) as Country[];

/** Dates arrive as YYYY-MM-DD or full timestamps. */
export function formatDate(value: string) {
  const date = new Date(value.length === 10 ? `${value}T12:00:00` : value);
  return date.toLocaleDateString("en-US", { year: "numeric", month: "short", day: "numeric" });
}

/** Loads one Django endpoint. `data` is null until it arrives. */
export function useApi<T>(path: string) {
  const [data, setData] = useState<T | null>(null);
  const [failed, setFailed] = useState(false);

  useEffect(() => {
    const controller = new AbortController();
    fetch(`/api/${path}/`, { signal: controller.signal })
      .then((response) => {
        if (!response.ok) throw new Error(`${path}: ${response.status}`);
        return response.json();
      })
      .then(setData)
      .catch((error) => {
        if (controller.signal.aborted) return;
        console.error(error);
        setFailed(true);
      });
    return () => controller.abort();
  }, [path]);

  return { data, failed };
}
