
import React from "react";

function BusinessDescription({ description, updateField }) {
  return (
    <div>
      <h1>Tell us about your business</h1>
      <p>Write in English or Arabic. The agent works out the rest.</p>

      <textarea
        className="field"
        placeholder="e.g. I run a small streetwear brand in Cairo launching a summer collection."
        value={description}
        onChange={(e) => updateField("description", e.target.value)}
      />
    </div>
  );
}

export default BusinessDescription;
