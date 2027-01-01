import React from "react";
import { AbsoluteFill, useCurrentFrame, useVideoConfig } from "remotion";

// Seizoenslaag (Wes 2026-12-11: "december: kerstboom op de achtergrond, meer effecten, bam"):
// vallende sneeuw + warme lichtjes-bokeh. Storyboard: "season": {"snow": 1, "bokeh": 1, "start": 0, "end": 99}
const rnd = (i: number, k: number) => {
  const x = Math.sin(i * 127.1 + k * 311.7) * 43758.5453;
  return x - Math.floor(x);
};

export const SeasonLayer: React.FC<{ cfg: any }> = ({ cfg }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const t = frame / fps;
  if (!cfg || t < (cfg.start ?? 0) || t > (cfg.end ?? 1e9)) return null;
  const n = Math.round(70 * (cfg.snow ?? 1));
  const flakes = [];
  for (let i = 0; i < n; i++) {
    const depth = 0.35 + rnd(i, 1) * 0.65; // dichterbij = groter, sneller, scherper
    const size = 4 + depth * 13;
    const speed = 70 + depth * 170; // px per seconde
    const x0 = rnd(i, 2) * 1080;
    const y = ((rnd(i, 3) * 2100 + t * speed) % 2100) - 90;
    const x = x0 + Math.sin(t * (0.6 + rnd(i, 4)) + i) * 26 * depth;
    flakes.push(
      <div
        key={i}
        style={{
          position: "absolute",
          left: x,
          top: y,
          width: size,
          height: size,
          borderRadius: "50%",
          background: "rgba(255,255,255,0.95)",
          opacity: 0.35 + depth * 0.55,
          filter: depth < 0.55 ? "blur(2px)" : depth > 0.9 ? "blur(0.4px)" : "blur(1px)",
          boxShadow: "0 0 8px rgba(255,255,255,0.6)",
        }}
      />,
    );
  }
  const nb = Math.round(10 * (cfg.bokeh ?? 0));
  const cols = ["255,190,90", "255,80,70", "255,220,150", "120,220,140"];
  const bokeh = [];
  for (let i = 0; i < nb; i++) {
    const s = 60 + rnd(i, 5) * 120;
    const tw = 0.5 + 0.5 * Math.sin(t * (1 + rnd(i, 6)) + i * 2);
    const side = i % 2 ? 0 : 1; // alleen langs de randen, niet over het gezicht
    bokeh.push(
      <div
        key={`b${i}`}
        style={{
          position: "absolute",
          left: side ? 1080 - s * 0.7 - rnd(i, 7) * 140 : -s * 0.3 + rnd(i, 7) * 140,
          top: 200 + rnd(i, 8) * 1300,
          width: s,
          height: s,
          borderRadius: "50%",
          background: `radial-gradient(circle, rgba(${cols[i % 4]},0.55) 0%, rgba(${cols[i % 4]},0.15) 55%, rgba(0,0,0,0) 72%)`,
          opacity: 0.35 + 0.45 * tw,
          mixBlendMode: "screen",
        }}
      />,
    );
  }
  return (
    <AbsoluteFill style={{ pointerEvents: "none" }}>
      {bokeh}
      {flakes}
    </AbsoluteFill>
  );
};
