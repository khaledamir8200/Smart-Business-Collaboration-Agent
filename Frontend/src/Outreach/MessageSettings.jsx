
import React from "react";

function MessageSettings({
  channel,
  setChannel,
  language,
  setLanguage,
  tone,
  setTone
}) {
  return (
    <>
      <div className="stack small-gap">
        <h2>Channel</h2>
        <div className="row">
          {["Email", "WhatsApp", "LinkedIn"].map((item) => (
            <button
              key={item}
              className={`chip ${channel === item ? "on" : ""}`}
              onClick={() => setChannel(item)}
            >
              {item}
            </button>
          ))}
        </div>
      </div>

      <div className="stack small-gap">
        <h2>Language</h2>
        <div className="row">
          {["EN", "AR"].map((item) => (
            <button
              key={item}
              className={`chip ${language === item ? "on" : ""}`}
              onClick={() => setLanguage(item)}
            >
              {item}
            </button>
          ))}
        </div>
      </div>

      <div className="stack small-gap">
        <h2>Tone</h2>
        <div className="row">
          {["Formal", "Friendly", "Casual"].map((item) => (
            <button
              key={item}
              className={`chip ${tone === item ? "on" : ""}`}
              onClick={() => setTone(item)}
            >
              {item}
            </button>
          ))}
        </div>
      </div>
    </>
  );
}

export default MessageSettings;
