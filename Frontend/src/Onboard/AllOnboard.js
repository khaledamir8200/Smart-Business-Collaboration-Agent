
import React from "react";

import BusinessDescription from "./BusinessDescription";
import WebsiteAndUpload from "./WebsiteAndUpload";
import GoalSelector from "./GoalSelector";
import BudgetSelector from "./BudgetSelector";
import BusinessSummary from "./BusinessSummary";

function AllOnboard({ onFindPartners, businessData, setBusinessData }) {

  const updateField = (field, value) => {
    setBusinessData((prev) => ({
      ...prev,
      [field]: value,
    }));
  };

  const handleSubmit = () => {
    if (!businessData.description.trim()) {
      alert("Please describe your business first.");
      return;
    }

    onFindPartners();
  };

  return (
    <section className="page-grid two-columns">

      <div className="glass stack">

        <BusinessDescription
          description={businessData.description}
          updateField={updateField}
        />

        <WebsiteAndUpload
          website={businessData.website}
          updateField={updateField}
        />

        <GoalSelector
          selectedGoal={businessData.goal}
          updateField={updateField}
        />

        <BudgetSelector
          selectedBudget={businessData.budget}
          updateField={updateField}
        />

        <input
          className="field"
          placeholder="Preferred cities (optional)"
          value={businessData.cities}
          onChange={(e) => updateField("cities", e.target.value)}
        />

        <button className="btn pri" onClick={handleSubmit}>
          Find partners
        </button>

      </div>

      <BusinessSummary businessData={businessData} />

    </section>
  );
}

export default AllOnboard;
