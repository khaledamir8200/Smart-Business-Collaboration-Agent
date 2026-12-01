
import React from "react";

function WeightAdjuster({ criteria, weights, updateWeight }) {
  return (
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
              onChange={(e) => updateWeight(index, e.target.value)}
            />
          </div>
        ))}
      </div>
    </div>
  );
}

export default WeightAdjuster;
