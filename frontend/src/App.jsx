import { useState } from "react";
import MapView from "./components/MapView";
import LayerPanel from "./components/LayerPanel";
import FeatureDetail from "./components/FeatureDetail";

export default function App() {
  const [activeLayers, setActiveLayers] = useState(["roads"]);
  const [selectedFeature, setSelectedFeature] = useState(null);

  const toggleLayer = (name) =>
    setActiveLayers((prev) =>
      prev.includes(name) ? prev.filter((l) => l !== name) : [...prev, name]
    );

  return (
    <div style={{ position: "relative", height: "100vh", width: "100vw" }}>
      <MapView activeLayers={activeLayers} onFeatureClick={setSelectedFeature} />
      <LayerPanel active={activeLayers} onToggle={toggleLayer} />
      <FeatureDetail feature={selectedFeature} onClose={() => setSelectedFeature(null)} />
    </div>
  );
}
