
import React from "react";
import { criteria, calculateScore } from "../Data/mockData";

import PartnerHeader from "./PartnerHeader";
import FitAnalysis from "./FitAnalysis";
import PartnerBenefits from "./PartnerBenefits";
import StartPlan from "./StartPlan";
import ContactCard from "./ContactCard";
import ThirtyDayPlan from "./ThirtyDayPlan";
import KPIsAndRisks from "./KPIsAndRisks";

function AllBrief({
  partner,
  weights,
  setActivePage,
  updatePartnerStatus
}) {
  if (!partner) {
    return (
      <div className="glass">
        <h2>No partner selected</h2>

        <button
          className="btn pri"
          onClick={() => setActivePage("shortlist")}
        >
          Go to shortlist
        </button>
      </div>
    );
  }

    const score =
        typeof partner.score === "number"
            ? partner.score
            : calculateScore(partner, weights);
  return (
    <div className="page-grid brief-layout">

      <div className="stack">

        <PartnerHeader
          partner={partner}
          score={score}
        />

        <FitAnalysis
          partner={partner}
          weights={weights}
          criteria={criteria}
        />

        <PartnerBenefits partner={partner} />

        <StartPlan />
        
      </div>

      <div className="stack">

        <ContactCard
          partner={partner}
          setActivePage={setActivePage}
          updatePartnerStatus={updatePartnerStatus}
        />

        <ThirtyDayPlan />

        <KPIsAndRisks />

      </div>

    </div>
  );
}

export default AllBrief;
