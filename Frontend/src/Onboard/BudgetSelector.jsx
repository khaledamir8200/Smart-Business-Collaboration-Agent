
import React from "react";

const BUDGETS = ["Low", "Medium", "High"];

function BudgetSelector({ selectedBudget, updateField }) {
  return (
    <div className="stack small-gap">
      <h2>Budget</h2>

      <div className="row">
        {BUDGETS.map((budget) => (
          <button
            type="button"
            key={budget}
            className={`chip ${selectedBudget === budget ? "on" : ""}`}
            onClick={() => updateField("budget", budget)}
          >
            {budget}
          </button>
        ))}
      </div>
    </div>
  );
}

export default BudgetSelector;
