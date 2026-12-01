import React from "react";

function BrandVoice({ tone, setTone, language, setLanguage, onChange }) {
  return (
    <div className="glass stack">
      <h2>Brand voice</h2>

      <div className="row">
        {["Formal", "Friendly", "Casual"].map(item => (
          <button
            key={item}
            className={`chip ${tone === item ? "on" : ""}`}
            onClick={() => {
              setTone(item);
              onChange();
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
              onChange();
            }}
          >
            {item}
          </button>
        ))}
      </div>
    </div>
  );
}

export default BrandVoice;