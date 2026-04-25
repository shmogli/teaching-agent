"use client";

import type { ConceptMap } from "@/lib/types";

function layoutCircle<T extends { id: string }>(items: T[], r: number) {
  const n = Math.max(items.length, 1);
  const pts = new Map<string, { x: number; y: number }>();
  items.forEach((it, i) => {
    const a = (2 * Math.PI * i) / n - Math.PI / 2;
    pts.set(it.id, { x: r * Math.cos(a), y: r * Math.sin(a) });
  });
  return pts;
}

export function ConceptMapSvg({ map }: { map: ConceptMap }) {
  const w = 680;
  const h = 360;
  const center = { x: w / 2, y: h / 2 };
  const pts = layoutCircle(map.nodes, 130);

  return (
    <svg width={w} height={h} viewBox={`0 0 ${w} ${h}`}>
      <defs>
        <marker
          id="arrow"
          viewBox="0 0 10 10"
          refX="8"
          refY="5"
          markerWidth="6"
          markerHeight="6"
          orient="auto-start-reverse"
        >
          <path d="M 0 0 L 10 5 L 0 10 z" fill="rgba(0,0,0,0.35)" />
        </marker>
      </defs>

      {map.edges.map((e, idx) => {
        const a = pts.get(e.from);
        const b = pts.get(e.to);
        if (!a || !b) return null;
        const x1 = center.x + a.x;
        const y1 = center.y + a.y;
        const x2 = center.x + b.x;
        const y2 = center.y + b.y;
        const mx = (x1 + x2) / 2;
        const my = (y1 + y2) / 2;
        return (
          <g key={idx}>
            <line
              x1={x1}
              y1={y1}
              x2={x2}
              y2={y2}
              stroke="rgba(0,0,0,0.28)"
              strokeWidth={1.5}
              markerEnd="url(#arrow)"
            />
            {e.label ? (
              <text
                x={mx}
                y={my}
                textAnchor="middle"
                fontSize="11"
                fill="rgba(0,0,0,0.55)"
              >
                {e.label}
              </text>
            ) : null}
          </g>
        );
      })}

      {map.nodes.map((n) => {
        const p = pts.get(n.id) ?? { x: 0, y: 0 };
        const x = center.x + p.x;
        const y = center.y + p.y;
        return (
          <g key={n.id}>
            <rect
              x={x - 70}
              y={y - 20}
              width={140}
              height={40}
              rx={12}
              fill="white"
              stroke="rgba(0,0,0,0.18)"
            />
            <text
              x={x}
              y={y + 4}
              textAnchor="middle"
              fontSize="12"
              fill="rgba(0,0,0,0.82)"
            >
              {n.label}
            </text>
          </g>
        );
      })}
    </svg>
  );
}

