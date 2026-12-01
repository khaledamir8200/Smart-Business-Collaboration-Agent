import React, { useState } from "react";
import { calculateScore } from "../Data/mockData";

import AgentRefinement from "./AgentRefinement";
import ShortlistHeader from "./ShortlistHeader";
import PartnerList from "./PartnerList";

function AllShortlist({
    partners,
    weights,
    aiResponse,
    setSelectedPartner,
    setActivePage
}) {
  const [saved, setSaved] = useState([]);
  const [dismissed, setDismissed] = useState([]);

  const results = partners
    .filter((p) => !dismissed.includes(p.id))
    .map((p) => ({
      ...p,
      score: calculateScore(p, weights)
    }));

  const handleOpenBrief = (partner) => {
    setSelectedPartner(partner);
    setActivePage("brief");
  };
  
  const handleSave = (partnerId) => {
    setSaved((prev) =>
      [...new Set([...prev, partnerId])]
    );
  };

  const handleDismiss = (partnerId) => {
    setDismissed((prev) => [...prev, partnerId]);
  };

  return (
    <div className="grid side">
      <AgentRefinement />

      <div className="stack">

        <ShortlistHeader />

        <PartnerList
          partners={results}
          saved={saved}
          onOpenBrief={handleOpenBrief}
          onSave={handleSave}
          onDismiss={handleDismiss}
        />
            
      </div>
    </div>
  );
}

export default AllShortlist;
