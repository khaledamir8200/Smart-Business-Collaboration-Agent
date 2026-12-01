
import React from "react";
import PipelineColumn from "./PipelineColumn";

function PartnerPipeline({ partners, stages, updatePartnerStatus }) {
  return (
    <div className="pipeline">
      {stages.map((stage) => (
        <PipelineColumn
          key={stage}
          stage={stage}
          partners={partners}
          stages={stages}
          updatePartnerStatus={updatePartnerStatus}
        />
      ))}
    </div>
  );
}

export default PartnerPipeline;
