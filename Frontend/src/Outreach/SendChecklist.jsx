
import React from "react";

const CHECKLIST = [
  "Name is correct",
  "Offer is clear",
  "Next step is clear"
];

function SendChecklist() {
  return (
    <div className="glass stack">
      <h2>Before you send</h2>

      {CHECKLIST.map((item) => (
        <label className="checkbox" key={item}>
          <input type="checkbox" />
          {item}
        </label>
      ))}
    </div>
  );
}

export default SendChecklist;
