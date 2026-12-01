import React from "react";
import { criteria, calculateScore } from "../Data/mockData";

function AllBrief({ partner, weights, setActivePage, updatePartnerStatus }) {
  if (!partner) {
    return (
      <div className="glass">
        <h2>No partner selected</h2>
        <button className="btn pri" onClick={() => setActivePage("shortlist")}>
          Go to shortlist
        </button>
      </div>
    );
  }

  return (
    <div className="page-grid brief-layout">
      <div className="stack">
        <div className="row " style={{ gap: "4px" }}>
          <h1>{partner.name}</h1>
            <span className="chip" style={{marginLeft:"220px"}}>{partner.industry}</span>
            <span className="chip">{partner.city}</span>
                  <span className="score">
                      {Number(
                          partner.score !== undefined
                              ? partner.score
                              : calculateScore(partner, weights)
                      ).toFixed(1)}
                  </span>
          
        </div>

              <div className="glass stack">
                  <h2>Fit analysis</h2>

                  {Array.isArray(partner.scores) ? (
                      criteria.map((criterion, index) => (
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
                      ))
                  ) : partner.breakdown ? (
                      Object.entries(partner.breakdown).map(([key, value]) => {
                          const numericValue = Number(value);
                          const percentage = Math.max(
                              0,
                              Math.min(100, numericValue <= 1 ? numericValue * 100 : numericValue)
                          );

                          const label = key
                              .replaceAll("_", " ")
                              .replace(/\b\w/g, char => char.toUpperCase());

                          return (
                              <div key={key}>
                                  <div className="row between">
                                      <span>{label}</span>
                                      <span>{Number.isFinite(numericValue) ? numericValue : value}</span>
                                  </div>

                                  <div className="meter">
                                      <b style={{ width: `${percentage}%` }} />
                                  </div>
                              </div>
                          );
                      })
                  ) : (
                      <p>Fit analysis is not available for this partner.</p>
                  )}
              </div>

              <div className="grid-two">
                  <div className="glass">
                      <h2>You gain</h2>
                      <p>
                          {partner.youGain ||
                              partner.collaboration_ideas?.[0] ||
                              "Explore potential collaboration benefits."}
                      </p>
                  </div>

                  <div className="glass">
                      <h2>They gain</h2>
                      <p>
                          {partner.theyGain ||
                              partner.collaboration_ideas?.[1] ||
                              "Explore mutual business benefits."}
                      </p>
                  </div>
              </div>

        <div className="glass">
          <h2>How to start</h2>
          <p>
            Send an introduction, propose a trial collaboration, and agree on
            the expected deliverables and deadline.
          </p>
        </div>
      </div>

      <div className="stack">
        <div className="glass stack">
          <h2>Contact</h2>

          <div className="kv">
            <span>Email</span>
            <span>{partner.email || "Not available"}</span>
          </div>

          <div className="kv">
            <span>Phone</span>
            <span>{partner.phone || "Not available"}</span>
          </div>

          <button className="btn pri" onClick={() => setActivePage("outreach")}>
            Draft outreach
          </button>

          <button
            className="btn"
            onClick={() => {
              updatePartnerStatus(partner.id, "Not contacted");
              setActivePage("track");
            }}
          >
            Add to pipeline
          </button>
        </div>

        <div className="glass">
          <h2>30-day plan</h2>
          {[
            ["Week 1", "Introduction"],
            ["Week 2", "Agree scope"],
            ["Week 3", "Trial collaboration"],
            ["Week 4", "Review results"],
          ].map(([week, task]) => (
            <div className="kv" key={week}>
              <span>{week}</span>
              <span>{task}</span>
            </div>
          ))}
        </div>

        <div className="glass">
          <h2>KPIs and risks</h2>
          <p>KPIs: content pieces, reach and leads.</p>
          <p>Risk: timing conflicts. Solution: agree on deadlines.</p>
        </div>
      </div>
    </div>
  );
}

export default AllBrief;
