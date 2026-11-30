
import React, { useState } from "react";

function WebsiteAndUpload({ website, updateField }) {
  const [csvFile, setCsvFile] = useState(null);

  return (
    <>
      <div className="row upload-row">
        <input
          className="field"
          placeholder="Website link (optional)"
          value={website}
          onChange={(e) => updateField("website", e.target.value)}
        />

        <label className="btn upload-btn">
          Upload CSV
          <input
            type="file"
            accept=".csv"
            hidden
            onChange={(e) => setCsvFile(e.target.files[0] || null)}
          />
        </label>
      </div>

      {csvFile && <p className="file-name">{csvFile.name}</p>}
    </>
  );
}

export default WebsiteAndUpload;
