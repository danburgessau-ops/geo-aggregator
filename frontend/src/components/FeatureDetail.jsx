export default function FeatureDetail({ feature, onClose }) {
  if (!feature) return null;
  const p = feature.properties;

  return (
    <div style={styles.panel}>
      <button style={styles.close} onClick={onClose}>✕</button>
      <h3 style={styles.title}>{p.name || p.damage_type || "Feature"}</h3>
      <table style={styles.table}>
        <tbody>
          {Object.entries(p).map(([k, v]) => (
            v != null && k !== "mapillary_thumb" && (
              <tr key={k}>
                <td style={styles.key}>{k}</td>
                <td style={styles.val}>{String(v)}</td>
              </tr>
            )
          ))}
        </tbody>
      </table>
      {p.image_url && (
        <a href={`http://localhost:8000${p.image_url}`} target="_blank" rel="noreferrer">
          <img
            src={`http://localhost:8000${p.image_url}`}
            alt="Street view"
            style={styles.thumb}
            onError={(e) => { e.target.style.display = "none"; }}
          />
        </a>
      )}
    </div>
  );
}

const styles = {
  panel: {
    position: "absolute", bottom: 20, left: 10, zIndex: 1000,
    background: "white", borderRadius: 8, padding: "12px 16px",
    boxShadow: "0 2px 8px rgba(0,0,0,0.2)", maxWidth: 300, maxHeight: "60vh", overflowY: "auto",
  },
  close: { float: "right", border: "none", background: "none", cursor: "pointer", fontSize: 16 },
  title: { marginBottom: 10, fontSize: 14, fontWeight: 700, paddingRight: 24 },
  table: { width: "100%", borderCollapse: "collapse", fontSize: 12 },
  key: { color: "#666", paddingRight: 8, paddingBottom: 4, verticalAlign: "top", whiteSpace: "nowrap" },
  val: { paddingBottom: 4, wordBreak: "break-all" },
  thumb: { marginTop: 10, width: "100%", borderRadius: 4 },
};
