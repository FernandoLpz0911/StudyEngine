import { useEffect, useState } from "react";
import { api } from "../api";
import DistributionPlot from "./DistributionPlot";
import type { Curve, DistFamily } from "../types";

/**
 * Pick a distribution, move its parameters and see how the shape changes. Nothing here is
 * graded.
 */

export default function Distributions() {
  const [families, setFamilies] = useState<DistFamily[]>([]);
  const [key, setKey] = useState<string>("normal");
  const [params, setParams] = useState<Record<string, number>>({});
  const [range, setRange] = useState<{ lo: number; hi: number } | null>(null);
  const [curve, setCurve] = useState<Curve | null>(null);

  useEffect(() => {
    api.distributions().then(setFamilies).catch(() => {});
  }, []);

  const family = families.find((f) => f.key === key);

  // Reset the parameters and the selected interval when switching.
  useEffect(() => {
    if (!family) return;
    setParams(Object.fromEntries(family.params.map((p) => [p.name, p.default])));
    setRange(null);
  }, [family?.key]);

  useEffect(() => {
    if (!family || !Object.keys(params).length) return;
    api.distribution(key, params, range ?? undefined).then(setCurve).catch(() => {});
  }, [key, params, range]);

  if (!families.length) return <div className="muted">Loading…</div>;

  return (
    <div className="dists">
      <div className="dist-picker">
        {families.map((f) => (
          <button
            key={f.key}
            className={
              (f.key === key ? "chip active" : "chip") +
              (f.off_syllabus ? " off-syllabus" : "")
            }
            onClick={() => setKey(f.key)}
            title={f.off_syllabus ? "Not on the Exam P syllabus" : undefined}
          >
            {f.name}
            {f.off_syllabus && " ·"}
          </button>
        ))}
      </div>

      {family && (
        <>
          <h2 className="dist-title">
            {family.name}
            <span className="muted small"> · {family.kind}</span>
          </h2>
          <p className="muted dist-blurb">{family.blurb}</p>
          {family.off_syllabus && (
            <p className="note dist-off">
              Not on the Exam P syllabus, so you can skip it for the exam.
            </p>
          )}

          <div className="dist-card">
            <h3>What it models</h3>
            <p>{family.models}</p>
            <h3>For example</h3>
            <ul className="dist-examples">
              {family.examples.map((e) => (
                <li key={e}>{e}</li>
              ))}
            </ul>
            <p className="dist-tell">
              <b>Spotting it:</b> {family.tell}
            </p>
            {family.caution && (
              <p className="dist-caution">
                <b>Watch out:</b> {family.caution}
              </p>
            )}
          </div>

          {curve && (
            <DistributionPlot
              curve={curve}
              onRange={(lo, hi) => setRange(hi > lo ? { lo, hi } : null)}
            />
          )}

          <p className="muted small">
            Drag across the plot to shade an interval. Its area is the probability.
            {range && (
              <button className="btn ghost small-btn dist-clear" onClick={() => setRange(null)}>
                clear
              </button>
            )}
          </p>

          <div className="dist-controls">
            {family.params.map((p) => (
              <label key={p.name} className="dist-control">
                <span className="dist-control-head">
                  {p.label}
                  <b>{params[p.name]?.toFixed(p.step < 1 ? 2 : 0)}</b>
                </span>
                <input
                  type="range"
                  min={p.min}
                  max={p.max}
                  step={p.step}
                  value={params[p.name] ?? p.default}
                  onChange={(e) =>
                    setParams((prev) => ({ ...prev, [p.name]: Number(e.target.value) }))
                  }
                />
                {p.effect && <span className="muted small dist-effect">{p.effect}</span>}
              </label>
            ))}
          </div>

          {family.related.length > 0 && (
            <div className="dist-card">
              <h3>How it relates to the others</h3>
              <p className="muted small">
                Many of these are special cases of each other.
              </p>
              <ul className="dist-related">
                {family.related.map((r) => (
                  <li key={r.key}>
                    <button className="btn ghost small-btn" onClick={() => setKey(r.key)}>
                      {families.find((f) => f.key === r.key)?.name ?? r.key} →
                    </button>
                    <span>{r.note}</span>
                  </li>
                ))}
              </ul>
            </div>
          )}
        </>
      )}
    </div>
  );
}
