import React, { useState } from "react";
import { calculateScore } from "../Data/mockData";

function AllShortlist({
    partners,
    weights,
    aiResponse,
    setSelectedPartner,
    setActivePage
}) {
    const [saved, setSaved] = useState([]);
    const [dismissed, setDismissed] = useState([]);

    const aiPartners = Array.isArray(aiResponse?.recommendations)
        ? aiResponse.recommendations.map((partner, index) => ({
            ...partner,
            id: partner.company_id ?? partner.id ?? index,
            description: partner.reason || "No description available.",
            youGain: partner.collaboration_ideas?.[0] || "Explore collaboration opportunities.",
            theyGain: partner.collaboration_ideas?.[1] || "Explore mutual business benefits."
        }))
        : [];

    const sourcePartners = aiPartners.length > 0 ? aiPartners : partners;

    const results = sourcePartners
        .filter(partner => !dismissed.includes(partner.id))
        .map(partner => ({
            ...partner,
            score: aiPartners.length > 0
                ? Number(partner.score ?? 0)
                : calculateScore(partner, weights)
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
                                  {partner.industry
                                      ? partner.industry.replaceAll("_", " ")
                                          .replace(/\b\w/g, char => char.toUpperCase())
                                      : "Industry unavailable"}
                                  {" · "}
                                  {partner.city || "City unavailable"}
                                  {partner.size && ` · ${partner.size}`}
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

