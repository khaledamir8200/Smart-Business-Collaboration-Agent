
import React from "react";

function ShortlistHeader() {
  return (
    <div className="row between">
      <div className="row" style={{ gap: "8px" }}>
        <span className="chip">City: Any</span>
        <span className="chip">Industry: Any</span>
        <span className="chip">Min score: 50</span>
      </div>

      <button className="btn">
        Compare (2)
      </button>
    </div>
  );
}

export default ShortlistHeader;
