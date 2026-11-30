
import React from "react";
import { calculateScore, criteria } from "../Data/mockData";

function AllDecide({ partners, weights, setWeights }) {
  const ranked = partners
    .map(p => ({
      ...p,
      score: calculateScore(p, weights)
    }))
    .sort((a, b) => b.score - a.score);

  const updateWeight = (index, value) => {
    setWeights(prev => prev.map((w, i) =>
      i === index ? Number(value) : w
    ));
  };

  const effortLabel = value =>
    value < 0.3 ? "Low" : value < 0.7 ? "Medium" : "High";

  return (
    <div className="stack">
      <div className="glass">
        <h2>Recommendation</h2>
        <p className="recommendation">
          {ranked.length
            ? `Start with ${ranked[0].name}${
                ranked[1] ? ` and ${ranked[1].name}` : ""
              }. They have the highest fit scores under your current weights.`
            : "No partners available."}
        </p>
      </div>

      <div className="page-grid two-columns">
        <div className="glass">
          <h2>Priority matrix</h2>

          <div className="matrix">
            <span className="matrix-zone">Do first</span>

            {ranked.map((p, index) => (
              <div
                key={p.id}
                className="matrix-point"
                title={p.name}
                style={{
                  left: `${p.effort * 85}%`,
                  top: `${(1 - p.score / 100) * 85}%`
                }}
              >
                {String.fromCharCode(65 + index)}
              </div>
            ))}
          </div>

          <p>Up: Fit score · Right: Effort</p>
        </div>

        <div className="glass">
          <h2>Comparison</h2>

          {ranked.map((p, index) => (
            <div className="kv" key={p.id}>
              <span>{index + 1}. {p.name}</span>
              <span>
                {p.score.toFixed(1)} · {effortLabel(p.effort)} effort
              </span>
            </div>
          ))}
        </div>
      </div>

      <div className="glass stack">
        <h2>What-if weights</h2>

        <div className="weight-grid">
          {criteria.map((criterion, index) => (
            <div key={criterion}>
              <div className="row between">
                <label>{criterion}</label>
                <b>{weights[index]}</b>
              </div>

              <input
                type="range"
                min="0"
                max="50"
                value={weights[index]}
                onChange={e => updateWeight(index, e.target.value)}
              />
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}

export default AllDecide;
