
import React from "react";

const PLAN = [
  ["Week 1", "Introduction"],
  ["Week 2", "Agree scope"],
  ["Week 3", "Trial collaboration"],
  ["Week 4", "Review results"]
];

function ThirtyDayPlan() {
  return (
    <div className="glass">
      <h2>30-day plan</h2>

      {PLAN.map(([week, task]) => (
        <div className="kv" key={week}>
          <span>{week}</span>
          <span>{task}</span>
        </div>
      ))}
    </div>
  );
}

export default ThirtyDayPlan;
