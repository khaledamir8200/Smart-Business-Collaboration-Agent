import React from "react";

function ScoringWeights({ criteria, weights, setWeights, onChange }) {
  return (
    <div className="glass stack">
      <h2>Scoring weights</h2>

      {criteria.map((item, index) => (
        <div key={item}>
          <div className="row between">
            <span>{item}</span>
            <b>{weights[index]}</b>
          </div>

          <input
            type="range"
            min="0"
            max="50"
            value={weights[index]}
            onChange={e => onChange(index, Number(e.target.value))}
          />
        </div>
      ))}
    </div>
  );
}

export default ScoringWeights;