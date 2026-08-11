interface BarChartDatum {
  label: string;
  value: number;
}

const COLORS = ["#4338ca", "#6d28d9", "#0891b2", "#b45309", "#15803d", "#b91c1c"];

export function BarChart({
  data,
  horizontal = false,
  height = 220,
}: {
  data: BarChartDatum[];
  horizontal?: boolean;
  height?: number;
}) {
  const max = Math.max(1, ...data.map((d) => d.value));

  if (data.length === 0) {
    return (
      <div style={{ color: "var(--color-text-muted)", fontSize: 14, padding: "24px 0" }}>
        No data yet.
      </div>
    );
  }

  if (horizontal) {
    return (
      <div style={{ display: "flex", flexDirection: "column", gap: 8 }}>
        {data.map((d, i) => (
          <div key={d.label} style={{ display: "flex", alignItems: "center", gap: 10 }}>
            <div style={{ width: 130, fontSize: 13, color: "var(--color-text)", flexShrink: 0 }}>
              {d.label}
            </div>
            <div style={{ flex: 1, background: "var(--color-gray-tint)", borderRadius: 6, overflow: "hidden" }}>
              <div
                style={{
                  width: `${(d.value / max) * 100}%`,
                  minWidth: d.value > 0 ? 4 : 0,
                  background: COLORS[i % COLORS.length],
                  height: 22,
                  borderRadius: 6,
                  transition: "width 0.3s ease",
                }}
              />
            </div>
            <div style={{ width: 28, fontSize: 13, fontWeight: 600, textAlign: "right" }}>{d.value}</div>
          </div>
        ))}
      </div>
    );
  }

  const barWidth = 100 / data.length;
  return (
    <div style={{ display: "flex", alignItems: "flex-end", gap: 4, height, paddingTop: 20 }}>
      {data.map((d, i) => (
        <div
          key={d.label}
          style={{
            flex: 1,
            display: "flex",
            flexDirection: "column",
            alignItems: "center",
            justifyContent: "flex-end",
            height: "100%",
          }}
        >
          <div style={{ fontSize: 12, fontWeight: 700, marginBottom: 4 }}>{d.value}</div>
          <div
            style={{
              width: "70%",
              maxWidth: 56,
              height: `${Math.max(2, (d.value / max) * (height - 50))}px`,
              background: COLORS[i % COLORS.length],
              borderRadius: "6px 6px 2px 2px",
              transition: "height 0.3s ease",
            }}
          />
          <div
            style={{
              fontSize: 11.5,
              color: "var(--color-text-muted)",
              marginTop: 8,
              textAlign: "center",
              width: `${barWidth}%`,
              minWidth: 60,
            }}
          >
            {d.label}
          </div>
        </div>
      ))}
    </div>
  );
}
