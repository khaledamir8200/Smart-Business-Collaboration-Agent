
import React from "react";

const stages = [
  "Not contacted",
  "Contacted",
  "Replied",
  "Meeting",
  "Active",
  "Closed"
];

function AllTrack({ partners, updatePartnerStatus }) {
  const contacted = partners.filter(p =>
    p.status !== "Not contacted"
  ).length;

  const replies = partners.filter(p =>
    ["Replied", "Meeting", "Active", "Closed"].includes(p.status)
  ).length;

  const meetings = partners.filter(p =>
    p.status === "Meeting"
  ).length;

  return (
    <div className="stack">
      <div className="grid-four">
        {[
          ["Partners tracked", partners.length],
          ["Contacted", contacted],
          ["Replies", replies],
          ["Meetings", meetings]
        ].map(([label, value]) => (
          <div className="glass stat" key={label}>
            <b>{value}</b>
            <span>{label}</span>
          </div>
        ))}
      </div>

      <div className="pipeline">
        {stages.map(stage => {
          const stagePartners = partners.filter(
            p => p.status === stage
          );

          return (
            <div className="glass pipeline-column" key={stage}>
              <h2>{stage}</h2>

              {stagePartners.map(partner => (
                <div className="card" key={partner.id}>
                  <b>{partner.name}</b>
                  <p>{partner.industry} · {partner.city}</p>

                  <select
                    className="field"
                    value={partner.status}
                    onChange={e =>
                      updatePartnerStatus(partner.id, e.target.value)
                    }
                  >
                    {stages.map(s => (
                      <option key={s} value={s}>{s}</option>
                    ))}
                  </select>
                </div>
              ))}

              {stagePartners.length === 0 && (
                <p className="muted">No partners</p>
              )}
            </div>
          );
        })}
      </div>

      <div className="glass stack">
        <h2>Outcomes vs plan KPIs</h2>

        <div>
          <div className="row between">
            <span>Outreach sent</span>
            <span>{contacted} / {partners.length}</span>
          </div>
          <div className="meter">
            <b style={{
              width: `${partners.length ? contacted / partners.length * 100 : 0}%`
            }} />
          </div>
        </div>

        <div>
          <div className="row between">
            <span>Replies</span>
            <span>{replies} / {contacted}</span>
          </div>
          <div className="meter">
            <b style={{
              width: `${contacted ? replies / contacted * 100 : 0}%`
            }} />
          </div>
        </div>
      </div>
    </div>
  );
}

export default AllTrack;
