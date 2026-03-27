import { useCallback, useRef, useState } from "react";
import { MapContainer, TileLayer, GeoJSON, useMapEvents } from "react-leaflet";
import L from "leaflet";
import { useLayerData } from "../hooks/useLayerData";

const RISK_COLORS = { low: "#22c55e", medium: "#f59e0b", high: "#ef4444" };

function roadStyle(feature) {
  const color = RISK_COLORS[feature.properties.risk_level] ?? "#3b82f6";
  return { color, weight: 3, opacity: 0.8 };
}

function damageStyle() {
  return { radius: 6, fillColor: "#ef4444", color: "#fff", weight: 1, fillOpacity: 0.9 };
}

function rainfallStyle(feature) {
  const color = RISK_COLORS[feature.properties.risk_level] ?? "#3b82f6";
  return { radius: 8, fillColor: color, color: "none", fillOpacity: 0.5 };
}

function BoundsTracker({ onBoundsChange }) {
  useMapEvents({
    moveend: (e) => onBoundsChange(e.target.getBounds()),
    zoomend: (e) => onBoundsChange(e.target.getBounds()),
  });
  return null;
}

export default function MapView({ activeLayers, onFeatureClick, dateFilter }) {
  const [bounds, setBounds] = useState(null);

  const handleBoundsChange = useCallback((b) => setBounds(b), []);

  const pad = (n) => String(n).padStart(2, "0");
  const damageParams = dateFilter ? {
    captured_from: `${dateFilter.fromYear}-${pad(dateFilter.fromMonth)}-01`,
    captured_to: `${dateFilter.toYear}-${pad(dateFilter.toMonth)}-31`,
  } : {};

  const roads = useLayerData("roads", bounds, activeLayers.includes("roads"));
  const damage = useLayerData("road_damage", bounds, activeLayers.includes("road_damage"), damageParams);
  const rainfall = useLayerData("rainfall", bounds, activeLayers.includes("rainfall"));

  const onEachRoad = (feature, layer) => {
    layer.on("click", () => onFeatureClick(feature));
  };
  const onEachDamage = (feature, layer) => {
    layer.on("click", () => onFeatureClick(feature));
  };
  const onEachRainfall = (feature, layer) => {
    layer.on("click", () => onFeatureClick(feature));
  };

  return (
    <MapContainer
      center={[-36.76, 144.28]}
      zoom={13}
      style={{ height: "100%", width: "100%" }}
    >
      <TileLayer
        attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
        url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
      />
      <BoundsTracker onBoundsChange={handleBoundsChange} />

      {roads.data && (
        <GeoJSON key={JSON.stringify(bounds)} data={roads.data} style={roadStyle} onEachFeature={onEachRoad} />
      )}
      {damage.data && (
        <GeoJSON
          key={"dmg" + JSON.stringify(bounds)}
          data={damage.data}
          pointToLayer={(f, latlng) => L.circleMarker(latlng, damageStyle())}
          onEachFeature={onEachDamage}
        />
      )}
      {rainfall.data && (
        <GeoJSON
          key={"rain" + JSON.stringify(bounds)}
          data={rainfall.data}
          pointToLayer={(f, latlng) => L.circleMarker(latlng, rainfallStyle(f))}
          onEachFeature={onEachRainfall}
        />
      )}
    </MapContainer>
  );
}
