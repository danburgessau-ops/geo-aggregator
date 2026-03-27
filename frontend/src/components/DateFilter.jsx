const MONTHS = ["Jan","Feb","Mar","Apr","May","Jun","Jul","Aug","Sep","Oct","Nov","Dec"];
const currentYear = new Date().getFullYear();
const YEARS = Array.from({ length: currentYear - 2018 }, (_, i) => 2019 + i);

export default function DateFilter({ value, onChange }) {
  const { fromYear, fromMonth, toYear, toMonth } = value;

  const set = (key, val) => onChange({ ...value, [key]: Number(val) });

  return (
    <div style={styles.wrap}>
      <span style={styles.label}>From</span>
      <select style={styles.sel} value={fromMonth} onChange={e => set("fromMonth", e.target.value)}>
        {MONTHS.map((m, i) => <option key={m} value={i + 1}>{m}</option>)}
      </select>
      <select style={styles.sel} value={fromYear} onChange={e => set("fromYear", e.target.value)}>
        {YEARS.map(y => <option key={y} value={y}>{y}</option>)}
      </select>
      <span style={styles.label}>To</span>
      <select style={styles.sel} value={toMonth} onChange={e => set("toMonth", e.target.value)}>
        {MONTHS.map((m, i) => <option key={m} value={i + 1}>{m}</option>)}
      </select>
      <select style={styles.sel} value={toYear} onChange={e => set("toYear", e.target.value)}>
        {YEARS.map(y => <option key={y} value={y}>{y}</option>)}
      </select>
    </div>
  );
}

const styles = {
  wrap: {
    display: "flex", alignItems: "center", gap: 4, flexWrap: "wrap",
    background: "white", borderRadius: 8, padding: "8px 12px",
    boxShadow: "0 2px 8px rgba(0,0,0,0.2)", fontSize: 12,
    position: "absolute", top: 10, left: "50%", transform: "translateX(-50%)",
    zIndex: 1000, whiteSpace: "nowrap",
  },
  label: { color: "#666", fontWeight: 600, marginRight: 2 },
  sel: { padding: "2px 4px", borderRadius: 4, border: "1px solid #ccc", fontSize: 12 },
};
