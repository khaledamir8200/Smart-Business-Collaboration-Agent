import React from "react";
import { criteria } from "../Data/mockData";

import ScoringWeights from "./ScoringWeights";
import BrandVoice from "./BrandVoice";
import DataSources from "./DataSources";

function AllSettings({ weights, setWeights }) {
  const [tone, setTone] = React.useState("Friendly");
  const [language, setLanguage] = React.useState("English");
  const [saved, setSaved] = React.useState(false);

  const updateWeight = (index, value) => {
    const updated = [...weights];
    updated[index] = value;
    setWeights(updated);
    setSaved(false);
  };

  return (
    <div className="settings-container stack">
      <ScoringWeights
        criteria={criteria}
        weights={weights}
        onChange={updateWeight}
      />

      <BrandVoice
        tone={tone}
        setTone={setTone}
        language={language}
        setLanguage={setLanguage}
        onChange={() => setSaved(false)}
      />

      <DataSources />

      <button className="btn pri" onClick={() => setSaved(true)}>
        Save settings
      </button>

      {saved && <p>Settings saved for this session ✓</p>}
    </div>
  );
}

export default AllSettings;