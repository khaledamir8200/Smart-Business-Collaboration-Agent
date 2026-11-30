
import React from "react";

import TrackStats from "./TrackStats";
import PartnerPipeline from "./PartnerPipeline";
import OutcomeKPIs from "./OutcomeKPIs";

const stages = [
  "Not contacted",
  "Contacted",
  "Replied",
  "Meeting",
  "Active",
  "Closed"
];

function AllTrack({ partners, updatePartnerStatus }) {
  const contacted = partners.filter(
    (p) => p.status !== "Not contacted"
  ).length;

  const replies = partners.filter(
    (p) => ["Replied", "Meeting", "Active", "Closed"].includes(p.status)
  ).length;

  const meetings = partners.filter(
    (p) => p.status === "Meeting"
  ).length;

  return (
    <div className="stack">

      <TrackStats
        partners={partners}
        contacted={contacted}
        replies={replies}
        meetings={meetings}
      />

      <PartnerPipeline
        partners={partners}
        stages={stages}
        updatePartnerStatus={updatePartnerStatus}
      />

      <OutcomeKPIs
        partnersCount={partners.length}
        contacted={contacted}
        replies={replies}
      />

    </div>
  );
}

export default AllTrack;
