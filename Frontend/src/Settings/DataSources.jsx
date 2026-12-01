import React from "react";

function DataSources() {
  return (
    <div className="glass">
      <h2>Data sources</h2>

      <div className="kv">
        <span>CSV upload</span>
        <span className="badge">Available in UI</span>
      </div>

      <div className="kv">
        <span>Google Sheets</span>
        <span className="badge warn">Coming soon</span>
      </div>

      <div className="kv">
        <span>CRM / Webhook API</span>
        <span className="badge warn">Coming soon</span>
      </div>
    </div>
  );
}

export default DataSources;