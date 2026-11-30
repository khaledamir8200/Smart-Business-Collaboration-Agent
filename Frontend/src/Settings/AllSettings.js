
import React from "react";
import { criteria } from "../Data/mockData";

function AllSettings({ weights, setWeights }) {
  const [tone, setTone] = React.useState("Friendly");
  const [language, setLanguage] = React.useState("English");
  const [saved, setSaved] = React.useState(false);

  return (
    <div className="settings-container stack">
      <div className="glass stack">
        <h2>Scoring weights</h2>

        {criteria.map((item, index) => (
          <div key={item}>
            <div className="row between">
              <span>{item}</span>
              <b>{weights[index]}</b>
            </div>

            <input
              type="range"
              min="0"
              max="50"
              value={weights[index]}
              onChange={e => {
                const updated = [...weights];
                updated[index] = Number(e.target.value);
                setWeights(updated);
                setSaved(false);
              }}
            />
          </div>
        ))}
      </div>

      <div className="glass stack">
        <h2>Brand voice</h2>
        <div className="row">
          {["Formal", "Friendly", "Casual"].map(item => (
            <button
              key={item}
              className={`chip ${tone === item ? "on" : ""}`}
              onClick={() => {
                setTone(item);
                setSaved(false);
              }}
            >
              {item}
            </button>
          ))}
        </div>

        <h2>Language</h2>
        <div className="row">
          {["English", "العربية"].map(item => (
            <button
              key={item}
              className={`chip ${language === item ? "on" : ""}`}
              onClick={() => {
                setLanguage(item);
                setSaved(false);
              }}
            >
              {item}
            </button>
          ))}
        </div>
      </div>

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

      <button className="btn pri" onClick={() => setSaved(true)}>
        Save settings
      </button>

      {saved && <p>Settings saved for this session ✓</p>}
    </div>
  );
}

export default AllSettings;
