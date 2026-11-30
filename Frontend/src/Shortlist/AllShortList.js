
import React, { useState } from "react";
import { calculateScore } from "../Data/mockData";

function AllShortlist({
  partners,
  weights,
  setSelectedPartner,
  setActivePage
}) {
  const [saved, setSaved] = useState([]);
  const [dismissed, setDismissed] = useState([]);

  // Keep the original HTML order and display the first three partners.
  const results = partners
    .filter(p => !dismissed.includes(p.id))
    .map(p => ({
      ...p,
      score: calculateScore(p, weights)
    }));

  const displayedPartners = results.slice(0, 3);

  return (
    <div className="grid side">

      {/* LEFT COLUMN: Refine with the agent */}
      <div
        className="glass stack"
        style={{ minHeight: "600px" }}
      >
        <h2>Refine with the agent</h2>

        <div className="bubble me">
          Only partners in Giza
        </div>

        <div className="bubble ai">
          Updated. Showing Giza-based partners first.
        </div>

        <div
          className="stack"
          style={{ marginTop: "auto", gap: "10px" }}
        >
          <input
            className="field"
            placeholder="Why not Nile Events?"
          />

          <div className="row" style={{ gap: "8px" }}>
            <button className="chip">
              Why is #1 first?
            </button>

            <button className="chip">
              Make messages casual
            </button>
          </div>
        </div>
      </div>

      {/* RIGHT COLUMN: Partner shortlist */}
      <div className="stack">

        <div className="row between">
          <div className="row" style={{ gap: "8px" }}>
            <span className="chip">City: Any</span>
            <span className="chip">Industry: Any</span>
            <span className="chip">Min score: 50</span>
          </div>

          <button className="btn">
            Compare (2)
          </button>
        </div>

        <div id="cards" className="stack">

          {displayedPartners.map((partner, index) => (
            <div
              className="glass stack"
              style={{ gap: "12px" }}
              key={partner.id}
            >

              <div className="row between">
                <div className="row">
                  <span className="rank">
                    {index + 1}
                  </span>

                  <div>
                    <b>{partner.name}</b>

                    <p>
                      {partner.industry} · {partner.city} · {partner.size}
                    </p>
                  </div>
                </div>

                <div style={{ textAlign: "right" }}>
                  <span
                    className="score"
                    style={{ fontSize: "28px", margin: "10px" }}
                  >
                    {partner.score.toFixed(1)}
                  </span>

                  <p>/ 100</p>
                </div>
              </div>

              <div className="meter">
                <b
                  style={{
                    width: `${partner.score}%`
                  }}
                />
              </div>

              <p style={{ color: "#fff" }}>
                {partner.description}
              </p>

              <div className="row between">
                <p>You gain: {partner.youGain}</p>
                <p>They gain: {partner.theyGain}</p>
              </div>

              <div className="row" style={{ gap: "8px" }}>
                <button
                  className="btn pri"
                  onClick={() => {
                    setSelectedPartner(partner);
                    setActivePage("brief");
                  }}
                >
                  Open brief
                </button>

                <button
                  className="btn"
                  onClick={() => {
                    setSaved(prev =>
                      [...new Set([...prev, partner.id])]
                    );
                  }}
                >
                  {saved.includes(partner.id) ? "Saved ✓" : "Save"}
                </button>

                <button
                  className="btn"
                  onClick={() => {
                    setDismissed(prev => [...prev, partner.id]);
                  }}
                >
                  Dismiss
                </button>
              </div>

            </div>
          ))}

          {displayedPartners.length === 0 && (
            <div className="glass">
              No partners available.
            </div>
          )}

        </div>

        {results.length > 3 && (
          <p>{results.length - 3} more partners below</p>
        )}

      </div>
    </div>
  );
}

export default AllShortlist;

