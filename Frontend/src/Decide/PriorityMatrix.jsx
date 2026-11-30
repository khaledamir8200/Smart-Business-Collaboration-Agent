
import React from "react";

function PriorityMatrix({ ranked }) {
  return (
    <div className="glass">
      <h2>Priority matrix</h2>

      <div className="matrix">
        <span className="matrix-zone">Do first</span>

        {ranked.map((partner, index) => (
          <div
            key={partner.id}
            className="matrix-point"
            title={partner.name}
            style={{
              left: `${partner.effort * 85}%`,
              top: `${(1 - partner.score / 100) * 85}%`
            }}
          >
            {String.fromCharCode(65 + index)}
          </div>
        ))}
      </div>

      <p>Up: Fit score · Right: Effort</p>
    </div>
  );
}

export default PriorityMatrix;
