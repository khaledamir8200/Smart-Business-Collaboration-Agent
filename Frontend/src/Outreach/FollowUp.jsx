
import React from "react";

function FollowUp() {
  return (
    <div className="glass stack">
      <h2>Follow-up</h2>

      <input type="date" className="field" />

      <label className="checkbox">
        <input type="checkbox" />
        Remind me
      </label>
    </div>
  );
}

export default FollowUp;
