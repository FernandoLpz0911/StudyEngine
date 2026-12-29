import { useEffect, useMemo, useRef, useState } from "react";
import { api } from "../api";
import type { Curve } from "../types";

/** Plain SVG. The backend already computed the points, so a chart library is not needed. */

const W = 560;
const H = 220;
const PAD = { left: 34, right: 12, top: 12, bottom: 26 };

type Scale = (v: number) => number;

function scales(c: Curve): { sx: Scale; sy: Scale; yMax: number } {
  const xMin = c.xs[0] ?? 0;
  const xMax = c.xs[c.xs.length - 1] ?? 1;
  // Leave space above the peak, and keep a nearly flat density visible.
  const yMax = Math.max(...c.ys, 1e-9) * 1.12;
  const spanX = xMax - xMin || 1;
  return {
    sx: (v) => PAD.left + ((v - xMin) / spanX) * (W - PAD.left - PAD.right),
    sy: (v) => H - PAD.bottom - (v / yMax) * (H - PAD.top - PAD.bottom),
    yMax,
  };
}

function ticks(lo: number, hi: number, n = 5): number[] {
  if (!Number.isFinite(lo) || !Number.isFinite(hi) || hi <= lo) return [lo];
  return Array.from({ length: n }, (_, i) => lo + ((hi - lo) * i) / (n - 1));
}

function fmt(v: number): string {
  const a = Math.abs(v);
  if (a >= 1000) return v.toFixed(0);
  if (a >= 10) return v.toFixed(1);
  if (a >= 1) return v.toFixed(2);
  return v.toFixed(a < 0.01 ? 4 : 3);
}

/** One distribution. `lo` and `hi` shade an interval and show its area. */
export default function DistributionPlot({
  curve,
  onRange,
}: {
  curve: Curve;
  /** Set by the explorer to select an interval by dragging. */
  onRange?: (lo: number, hi: number) => void;
}) {
  const svgRef = useRef<SVGSVGElement | null>(null);
  const [drag, setDrag] = useState<{ from: number; to: number } | null>(null);
  const { sx, sy } = useMemo(() => scales(curve), [curve]);

  const xMin = curve.xs[0] ?? 0;
  const xMax = curve.xs[curve.xs.length - 1] ?? 1;
  const discrete = curve.kind === "discrete";

  const path = useMemo(() => {
    if (discrete) return "";
    return curve.xs.map((x, i) => `${i ? "L" : "M"}${sx(x)},${sy(curve.ys[i])}`).join(" ");
  }, [curve, sx, sy, discrete]);

  // Close the path so the shaded part is the area under the curve.
  const shadedPath = useMemo(() => {
    if (discrete || curve.lo === null || curve.hi === null) return "";
    const pts = curve.xs
      .map((x, i) => [x, curve.ys[i]] as const)
      .filter(([x]) => x >= (curve.lo as number) && x <= (curve.hi as number));
    if (pts.length < 2) return "";
    const top = pts.map(([x, y], i) => `${i ? "L" : "M"}${sx(x)},${sy(y)}`).join(" ");
    return `${top} L${sx(pts[pts.length - 1][0])},${sy(0)} L${sx(pts[0][0])},${sy(0)} Z`;
  }, [curve, sx, sy, discrete]);

  const inRange = (x: number) =>
    curve.lo !== null && curve.hi !== null && x >= curve.lo && x <= curve.hi;

  const xAt = (clientX: number): number => {
    const rect = svgRef.current?.getBoundingClientRect();
    if (!rect) return xMin;
    const frac = (clientX - rect.left) / rect.width;
    const px = frac * W;
    const t = (px - PAD.left) / (W - PAD.left - PAD.right);
    return xMin + Math.min(Math.max(t, 0), 1) * (xMax - xMin);
  };

  useEffect(() => {
    if (!drag || !onRange) return;
    const move = (e: PointerEvent) => setDrag((d) => (d ? { ...d, to: xAt(e.clientX) } : d));
    const up = () => {
      setDrag((d) => {
        if (d) onRange(Math.min(d.from, d.to), Math.max(d.from, d.to));
        return null;
      });
    };
    window.addEventListener("pointermove", move);
    window.addEventListener("pointerup", up);
    return () => {
      window.removeEventListener("pointermove", move);
      window.removeEventListener("pointerup", up);
    };
  }, [drag, onRange]);

  const live = drag ? { lo: Math.min(drag.from, drag.to), hi: Math.max(drag.from, drag.to) } : null;

  return (
    <div className="dist-plot">
      <svg
        ref={svgRef}
        viewBox={`0 0 ${W} ${H}`}
        className={onRange ? "dist-svg draggable" : "dist-svg"}
        onPointerDown={
          onRange
            ? (e) => {
                const x = xAt(e.clientX);
                setDrag({ from: x, to: x });
              }
            : undefined
        }
      >
        <line x1={PAD.left} y1={H - PAD.bottom} x2={W - PAD.right} y2={H - PAD.bottom}
              className="dist-axis" />
        <line x1={PAD.left} y1={PAD.top} x2={PAD.left} y2={H - PAD.bottom} className="dist-axis" />

        {ticks(xMin, xMax).map((t) => (
          <text key={t} x={sx(t)} y={H - PAD.bottom + 15} className="dist-tick">
            {fmt(t)}
          </text>
        ))}

        {live && (
          <rect x={sx(live.lo)} y={PAD.top} width={Math.max(sx(live.hi) - sx(live.lo), 1)}
                height={H - PAD.top - PAD.bottom} className="dist-drag" />
        )}

        {discrete ? (
          curve.xs.map((x, i) => (
            <g key={x}>
              <line x1={sx(x)} y1={sy(0)} x2={sx(x)} y2={sy(curve.ys[i])}
                    className={inRange(x) ? "dist-stem shaded" : "dist-stem"} />
              <circle cx={sx(x)} cy={sy(curve.ys[i])} r={2.5}
                      className={inRange(x) ? "dist-dot shaded" : "dist-dot"} />
            </g>
          ))
        ) : (
          <>
            {shadedPath && <path d={shadedPath} className="dist-shade" />}
            <path d={path} className="dist-curve" />
          </>
        )}
      </svg>

      <div className="dist-readout muted small">
        {curve.mean !== null && <span>mean {fmt(curve.mean)}</span>}
        {curve.variance !== null && <span>var {fmt(curve.variance)}</span>}
        {curve.shaded_prob !== null && curve.lo !== null && curve.hi !== null && (
          <span className="dist-prob">
            P({fmt(curve.lo)} ≤ X ≤ {fmt(curve.hi)}) = {curve.shaded_prob.toFixed(4)}
          </span>
        )}
      </div>
    </div>
  );
}

/** Fetches and draws a distribution at fixed parameters, for the explanation panel. */
export function DistributionFor({
  family,
  params,
  caption,
}: {
  family: string;
  params?: Record<string, number>;
  caption?: string;
}) {
  const [curve, setCurve] = useState<Curve | null>(null);
  useEffect(() => {
    api.distribution(family, params ?? {}).then(setCurve).catch(() => setCurve(null));
    // A new object on every render would fetch in a loop, so compare it as text.
  }, [family, JSON.stringify(params ?? {})]);

  if (!curve) return null;
  return (
    <div className="dist-embed">
      {caption && <div className="dist-caption muted small">{caption}</div>}
      <DistributionPlot curve={curve} />
    </div>
  );
}
