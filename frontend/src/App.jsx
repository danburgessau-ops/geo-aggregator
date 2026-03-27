import { useState } from "react";
import MapView from "./components/MapView";
import LayerPanel from "./components/LayerPanel";
import FeatureDetail from "./components/FeatureDetail";
import DateFilter from "./components/DateFilter";

const now = new Date();

export default function App() {
  const [activeLayers, setActiveLayers] = useState(["roads"]);
  const [selectedFeature, setSelectedFeature] = useState(null);
  const [dateFilter, setDateFilter] = useState({
    fromYear: 2022, fromMonth: 1,
    toYear: now.getFullYear(), toMonth: now.getMonth() + 1,
  });

  const toggleLayer = (name) =>
    setActiveLayers((prev) =>
      prev.includes(name) ? prev.filter((l) => l !== name) : [...prev, name]
    );

  return (
    <div style={{ position: "relative", height: "100vh", width: "100vw" }}>
      <MapView activeLayers={activeLayers} onFeatureClick={setSelectedFeature} dateFilter={dateFilter} />
      <LayerPanel active={activeLayers} onToggle={toggleLayer} />
      <DateFilter value={dateFilter} onChange={setDateFilter} />
      <FeatureDetail feature={selectedFeature} onClose={() => setSelectedFeature(null)} />
    </div>
  );
}
