const LAYERS = [
  { name: "roads", label: "Roads", category: "infrastructure" },
  { name: "road_damage", label: "Road Damage", category: "infrastructure" },
  { name: "rainfall", label: "Rainfall (14-day)", category: "environmental" },
];

export default function LayerPanel({ active, onToggle }) {
  return (
    <div style={styles.panel}>
      <h3 style={styles.title}>Layers</h3>
      {LAYERS.map((layer) => (
        <label key={layer.name} style={styles.row}>
          <input
            type="checkbox"
            checked={active.includes(layer.name)}
            onChange={() => onToggle(layer.name)}
          />
          <span style={styles.label}>{layer.label}</span>
          <span style={styles.category}>{layer.category}</span>
        </label>
      ))}
    </div>
  );
}

const styles = {
  panel: {
    position: "absolute", top: 10, right: 10, zIndex: 1000,
    background: "white", borderRadius: 8, padding: "12px 16px",
    boxShadow: "0 2px 8px rgba(0,0,0,0.2)", minWidth: 200,
  },
  title: { marginBottom: 10, fontSize: 14, fontWeight: 700 },
  row: { display: "flex", alignItems: "center", gap: 8, marginBottom: 8, cursor: "pointer", fontSize: 13 },
  label: { flex: 1 },
  category: { fontSize: 10, color: "#888", background: "#f0f0f0", padding: "2px 6px", borderRadius: 4 },
};
