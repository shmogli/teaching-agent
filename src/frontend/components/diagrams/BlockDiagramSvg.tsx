"use client";

import type { BlockDiagram } from "@/lib/types";

export function BlockDiagramSvg({ diagram }: { diagram: BlockDiagram }) {
  const w = 900;
  const h = 260;
  const blockW = 160;
  const blockH = 86;
  const gap = 22;
  const x0 = 22;
  const y0 = 70;

  const pos = new Map<string, { x: number; y: number }>();
  diagram.blocks.forEach((b, i) => {
    pos.set(b.id, { x: x0 + i * (blockW + gap), y: y0 });
  });

  return (
    <svg width={w} height={h} viewBox={`0 0 ${w} ${h}`}>
      <defs>
        <marker
          id="arrow2"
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

      <text
        x={22}
        y={26}
        fontSize="12"
        fill="rgba(0,0,0,0.55)"
        fontWeight={600}
      >
        {diagram.title}
      </text>

      {diagram.connections.map((c, idx) => {
        const a = pos.get(c.from);
        const b = pos.get(c.to);
        if (!a || !b) return null;
        const x1 = a.x + blockW;
        const y1 = a.y + blockH / 2;
        const x2 = b.x;
        const y2 = b.y + blockH / 2;
        const mx = (x1 + x2) / 2;
        const my = y1 - 14;
        return (
          <g key={idx}>
            <path
              d={`M ${x1} ${y1} C ${mx} ${y1}, ${mx} ${y2}, ${x2} ${y2}`}
              fill="none"
              stroke="rgba(0,0,0,0.28)"
              strokeWidth={1.5}
              markerEnd="url(#arrow2)"
            />
            {c.label ? (
              <text
                x={mx}
                y={my}
                textAnchor="middle"
                fontSize="11"
                fill="rgba(0,0,0,0.55)"
              >
                {c.label}
              </text>
            ) : null}
          </g>
        );
      })}

      {diagram.blocks.map((b) => {
        const p = pos.get(b.id) ?? { x: 0, y: 0 };
        return (
          <g key={b.id}>
            <rect
              x={p.x}
              y={p.y}
              width={blockW}
              height={blockH}
              rx={14}
              fill="white"
              stroke="rgba(0,0,0,0.18)"
            />
            <text
              x={p.x + 12}
              y={p.y + 24}
              fontSize="12"
              fill="rgba(0,0,0,0.82)"
              fontWeight={600}
            >
              {b.title}
            </text>
            {b.bullets?.slice(0, 2).map((line, i) => (
              <text
                key={i}
                x={p.x + 12}
                y={p.y + 44 + i * 16}
                fontSize="11"
                fill="rgba(0,0,0,0.55)"
              >
                • {line}
              </text>
            ))}
          </g>
        );
      })}
    </svg>
  );
}

