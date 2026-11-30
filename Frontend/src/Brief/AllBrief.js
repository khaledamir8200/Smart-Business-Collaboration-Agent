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
              {calculateScore(partner, weights).toFixed(1)}
            </span>
          
        </div>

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
                <b style={{ width: `${partner.scores[index] * 100}%` }} />
              </div>
            </div>
          ))}
        </div>

        <div className="grid-two">
          <div className="glass">
            <h2>You gain</h2>
            <p>{partner.youGain}</p>
          </div>

          <div className="glass">
            <h2>They gain</h2>
            <p>{partner.theyGain}</p>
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
