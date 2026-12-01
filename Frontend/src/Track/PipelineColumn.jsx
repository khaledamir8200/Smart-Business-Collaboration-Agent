
import React from "react";
import PipelineCard from "./PipelineCard";

function PipelineColumn({
  stage,
  partners,
  stages,
  updatePartnerStatus
}) {
  const stagePartners = partners.filter(
    (partner) => partner.status === stage
  );

  return (
    <div className="glass pipeline-column">
      <h2>{stage}</h2>

      {stagePartners.map((partner) => (
        <PipelineCard
          key={partner.id}
          partner={partner}
          stages={stages}
          updatePartnerStatus={updatePartnerStatus}
        />
      ))}

      {stagePartners.length === 0 && (
        <p className="muted">No partners</p>
      )}
    </div>
  );
}

export default PipelineColumn;
