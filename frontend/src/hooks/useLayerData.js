import { useEffect, useState, useCallback } from "react";

export function useLayerData(layerName, bounds, enabled, extraParams = {}) {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  const fetch_ = useCallback(async () => {
    if (!enabled || !bounds) return;
    const { _southWest: sw, _northEast: ne } = bounds;
    const bbox = `${sw.lng},${sw.lat},${ne.lng},${ne.lat}`;
    const params = new URLSearchParams({ bbox, ...extraParams });
    setLoading(true);
    try {
      const resp = await fetch(`/api/layers/${layerName}?${params}`);
      if (!resp.ok) throw new Error(`HTTP ${resp.status}`);
      setData(await resp.json());
    } catch (e) {
      setError(e.message);
    } finally {
      setLoading(false);
    }
  }, [layerName, bounds, enabled, extraParams]);

  useEffect(() => { fetch_(); }, [fetch_]);

  return { data, loading, error, refetch: fetch_ };
}
