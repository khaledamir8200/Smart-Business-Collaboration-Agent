
import React from "react";

function OutcomeKPIs({ partnersCount, contacted, replies }) {
  const outreachProgress = partnersCount
    ? (contacted / partnersCount) * 100
    : 0;

  const replyProgress = contacted
    ? (replies / contacted) * 100
    : 0;

  return (
    <div className="glass stack">
      <h2>Outcomes vs plan KPIs</h2>

      <div>
        <div className="row between">
          <span>Outreach sent</span>
          <span>{contacted} / {partnersCount}</span>
        </div>

        <div className="meter">
          <b style={{ width: `${outreachProgress}%` }} />
        </div>
      </div>

      <div>
        <div className="row between">
          <span>Replies</span>
          <span>{replies} / {contacted}</span>
        </div>

        <div className="meter">
          <b style={{ width: `${replyProgress}%` }} />
        </div>
      </div>
    </div>
  );
}

export default OutcomeKPIs;
