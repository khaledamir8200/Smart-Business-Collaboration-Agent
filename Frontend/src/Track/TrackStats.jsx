
import React from "react";

function TrackStats({ partners, contacted, replies, meetings }) {
  const stats = [
    ["Partners tracked", partners.length],
    ["Contacted", contacted],
    ["Replies", replies],
    ["Meetings", meetings]
  ];

  return (
    <div className="grid-four">
      {stats.map(([label, value]) => (
        <div className="glass stat" key={label}>
          <b>{value}</b>
          <span>{label}</span>
        </div>
      ))}
    </div>
  );
}

export default TrackStats;
