import React, { useState } from "react";

function AllOnboard({ onFindPartners, businessData, setBusinessData }) {
  const [csvFile, setCsvFile] = useState(null);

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
        <div>
          <h1>Tell us about your business</h1>
          <p>Write in English or Arabic. The agent works out the rest.</p>
        </div>

        <textarea
          className="field"
          placeholder="e.g. I run a small streetwear brand in Cairo launching a summer collection."
          value={businessData.description}
          onChange={(e) => updateField("description", e.target.value)}
        />

        <div className="row upload-row">
          <input
            className="field"
            placeholder="Website link (optional)"
            value={businessData.website}
            onChange={(e) => updateField("website", e.target.value)}
          />

          <label className="btn upload-btn">
            Upload CSV
            <input
              type="file"
              accept=".csv"
              hidden
              onChange={(e) => setCsvFile(e.target.files[0] || null)}
            />
          </label>
        </div>

        {csvFile && <p className="file-name">{csvFile.name}</p>}

        <div className="stack small-gap">
          <h2>Main goal</h2>
          <div className="row">
            {["Reach", "Sales", "Events", "Credibility"].map((goal) => (
              <button
                key={goal}
                className={`chip ${businessData.goal === goal ? "on" : ""}`}
                onClick={() => updateField("goal", goal)}
              >
                {goal}
              </button>
            ))}
          </div>
        </div>

        <div className="stack small-gap">
          <h2>Budget</h2>
          <div className="row">
            {["Low", "Medium", "High"].map((budget) => (
              <button
                key={budget}
                className={`chip ${businessData.budget === budget ? "on" : ""}`}
                onClick={() => updateField("budget", budget)}
              >
                {budget}
              </button>
            ))}
          </div>
        </div>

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

      <div className="glass stack">
        <h2>What I understood</h2>

        <div className="details">
          <div className="kv">
            <span>Business description</span>
            <span>{businessData.description || "Not provided"}</span>
          </div>

          <div className="kv">
            <span>Main goal</span>
            <span>{businessData.goal}</span>
          </div>

          <div className="kv">
            <span>Budget</span>
            <span>{businessData.budget}</span>
          </div>

          <div className="kv">
            <span>Preferred cities</span>
            <span>{businessData.cities || "Any"}</span>
          </div>

          <div className="kv">
            <span>Website</span>
            <span>{businessData.website || "Not provided"}</span>
          </div>
        </div>

        <div className="glass note notee">
          The AI agent will analyze your description and extract your business
          details. It can ask a follow-up question if necessary.
        </div>
      </div>
    </section>
  );
}

export default AllOnboard;
