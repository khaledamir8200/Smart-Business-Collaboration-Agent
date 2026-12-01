
import React from "react";

const GOALS = ["Reach", "Sales", "Events", "Credibility"];

function GoalSelector({ selectedGoal, updateField }) {
  return (
    <div className="stack small-gap">
      <h2>Main goal</h2>

      <div className="row">
        {GOALS.map((goal) => (
          <button
            type="button"
            key={goal}
            className={`chip ${selectedGoal === goal ? "on" : ""}`}
            onClick={() => updateField("goal", goal)}
          >
            {goal}
          </button>
        ))}
      </div>
    </div>
  );
}

export default GoalSelector;
