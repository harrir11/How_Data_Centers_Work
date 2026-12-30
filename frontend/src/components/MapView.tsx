import { useEffect, useRef, useState } from "react";
import * as maplibregl from "maplibre-gl";
import type { GeoJSONSource, MapLayerMouseEvent } from "maplibre-gl";
import workerUrl from "maplibre-gl/dist/maplibre-gl-worker.mjs?worker&url";
import "maplibre-gl/dist/maplibre-gl.css";
import type { Country, DataCenters, Grids, PowerLines, Status } from "../api";

export type Selection = { kind: "dataCenter"; id: number } | { kind: "grid"; slug: string };

type Props = {
  dataCenters: DataCenters | null;
  grids: Grids | null;
  powerLines: PowerLines | null;
  statuses: Status[];
  showGrids: boolean;
  showLines: boolean;
  focus: Country | "world";
  onSelect: (selection: Selection | null) => void;
};

// Vite needs to be told where MapLibre's background worker lives.
maplibregl.setWorkerUrl(workerUrl);

// Free map tiles, no key or account needed: https://openfreemap.org
const MAP_STYLE = "https://tiles.openfreemap.org/styles/dark";

// Southwest and northeast corners, so each view fits any screen size.
const VIEWS: Record<Props["focus"], [[number, number], [number, number]]> = {
  world: [[-128, -46], [156, 64]],
  US: [[-125, 24], [-66, 50]],
  UK: [[-8.7, 49.8], [2, 59.5]],
  AU: [[112, -44], [154, -10]],
};

const EMPTY = { type: "FeatureCollection" as const, features: [] };

export default function MapView(props: Props) {
  const { dataCenters, grids, powerLines, statuses, showGrids, showLines, focus } = props;
  const container = useRef<HTMLDivElement>(null);
  const mapRef = useRef<maplibregl.Map | null>(null);
  const [ready, setReady] = useState(false);
  const [styleFailed, setStyleFailed] = useState(false);

  // The click handler is set up once, so it reads the latest onSelect from here.
  const onSelect = useRef(props.onSelect);
  useEffect(() => {
    onSelect.current = props.onSelect;
  });

  useEffect(() => {
    const map = new maplibregl.Map({
      container: container.current!,
      style: MAP_STYLE,
      bounds: VIEWS.world,
      renderWorldCopies: false,
      attributionControl: {
        customAttribution:
          'Data centers: <a href="https://kiankyars.github.io/datacenter-atlas/">Data Center Atlas</a>, CC BY 4.0. Power lines: HIFLD, OpenStreetMap',
      },
    });
    mapRef.current = map;
    map.addControl(new maplibregl.NavigationControl({ showCompass: false }));
    map.on("error", (event) => {
      console.error(event.error);
      if (!map.isStyleLoaded() && !map.getSource("grids")) setStyleFailed(true);
    });

    map.on("style.load", () => {
      for (const id of ["grids", "power-lines", "data-centers"]) {
        map.addSource(id, { type: "geojson", data: EMPTY });
      }
      map.addLayer({
        id: "grids",
        type: "fill",
        source: "grids",
        paint: {
          "fill-color": [
            "match", ["get", "slug"],
            "us-eastern", "#5d7f9c",
            "us-western", "#8a6d9c",
            "us-texas", "#9c7a5d",
            "uk-gb", "#5d7f9c",
            "uk-ni", "#9c7a5d",
            "au-nem", "#5d7f9c",
            "au-wa", "#8a6d9c",
            "#9c7a5d",
          ],
          "fill-opacity": 0.3,
        },
      });
      map.addLayer({
        id: "grid-edges",
        type: "line",
        source: "grids",
        paint: { "line-color": "#e2d5b7", "line-opacity": 0.35, "line-width": 1 },
      });
      map.addLayer({
        id: "power-lines",
        type: "line",
        source: "power-lines",
        paint: {
          "line-color": "#f2dd6e",
          "line-opacity": 0.6,
          "line-width": ["interpolate", ["linear"], ["zoom"], 2, 0.6, 8, 2],
        },
      });
      map.addLayer({
        id: "data-centers",
        type: "circle",
        source: "data-centers",
        paint: {
          "circle-radius": ["interpolate", ["linear"], ["zoom"], 1, 2.5, 5, 5, 10, 9],
          // Planned sites are hollow, so color is not the only clue.
          "circle-color": [
            "match", ["get", "status"],
            "operating", "#6fc487",
            "construction", "#f09a3e",
            "stopped", "#8b8b8b",
            "#000",
          ],
          "circle-stroke-color": ["match", ["get", "status"], "planned", "#7fb8ff", "#000"],
          "circle-stroke-width": ["match", ["get", "status"], "planned", 2, 1],
        },
      });
      setReady(true);
    });

    map.on("click", (event) => {
      if (!map.getLayer("data-centers")) return;
      const { x, y } = event.point;
      // A few pixels of slack makes small dots easier to hit.
      const [dot] = map.queryRenderedFeatures([[x - 5, y - 5], [x + 5, y + 5]], {
        layers: ["data-centers"],
      });
      if (dot) return onSelect.current({ kind: "dataCenter", id: dot.properties.id });
      const [grid] = map.queryRenderedFeatures(event.point, { layers: ["grids"] });
      onSelect.current(grid ? { kind: "grid", slug: grid.properties.slug } : null);
    });
    const setCursor = (cursor: string) => (_event: MapLayerMouseEvent) => {
      map.getCanvas().style.cursor = cursor;
    };
    map.on("mouseenter", "data-centers", setCursor("pointer"));
    map.on("mouseleave", "data-centers", setCursor(""));

    return () => {
      map.remove();
      mapRef.current = null;
      setReady(false);
    };
  }, []);

  useEffect(() => {
    if (!ready) return;
    const map = mapRef.current!;
    map.getSource<GeoJSONSource>("grids")?.setData(grids ?? EMPTY);
    map.getSource<GeoJSONSource>("power-lines")?.setData(powerLines ?? EMPTY);
    map.getSource<GeoJSONSource>("data-centers")?.setData(dataCenters ?? EMPTY);
  }, [ready, grids, powerLines, dataCenters]);

  useEffect(() => {
    if (!ready) return;
    const map = mapRef.current!;
    const visibility = (on: boolean) => (on ? "visible" : "none");
    map.setLayoutProperty("grids", "visibility", visibility(showGrids));
    map.setLayoutProperty("grid-edges", "visibility", visibility(showGrids));
    map.setLayoutProperty("power-lines", "visibility", visibility(showLines));
    map.setFilter("data-centers", ["in", ["get", "status"], ["literal", statuses]]);
  }, [ready, showGrids, showLines, statuses]);

  useEffect(() => {
    if (ready) mapRef.current!.fitBounds(VIEWS[focus], { padding: 20 });
  }, [ready, focus]);

  return (
    <div className="MapView">
      <div ref={container} className="MapView-canvas" />
      {styleFailed && !ready && (
        <p className="MapView-error">The map could not load. Check your connection and reload the page.</p>
      )}
    </div>
  );
}
