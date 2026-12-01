
import React from "react";

function FitAnalysis({ partner, weights, criteria }) {
  return (
    <div className="glass stack">
      <h2>Fit analysis</h2>

      {criteria.map((criterion, index) => (
        <div key={criterion}>
          <div className="row between">
            <span>{criterion}</span>

            <span>
              {Math.round(partner.scores[index] * weights[index])}/{" "}
              {weights[index]}
            </span>
          </div>

          <div className="meter">
            <b
              style={{
                width: `${partner.scores[index] * 100}%`
              }}
            />
          </div>
        </div>
      ))}
    </div>
  );
}

export default FitAnalysis;
