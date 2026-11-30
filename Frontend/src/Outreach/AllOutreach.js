
import React, { useState } from "react";

function AllOutreach({ partner, businessData }) {
  const [channel, setChannel] = useState("Email");
  const [language, setLanguage] = useState("EN");
  const [tone, setTone] = useState("Friendly");
  const [copied, setCopied] = useState(false);

  const partnerName = partner?.name || "Partner";
  const businessName = businessData.description
    ? "our business"
    : "our business";

  const [message, setMessage] = useState("");

  React.useEffect(() => {
    setMessage(
      `Hi ${partnerName} team,\n\nWe are interested in exploring a potential collaboration with you. We believe there could be a great opportunity for both our businesses to benefit from working together.\n\nWould you be available to discuss this further?\n\nBest regards,\n${businessName}`
    );
  }, [partnerName, businessName]);

  const copyMessage = async () => {
    try {
      await navigator.clipboard.writeText(message);
      setCopied(true);
    } catch {
      alert("Unable to copy. Please copy the message manually.");
    }
  };

  return (
    <div className="page-grid two-columns">
      <div className="glass stack">
        <h1 className="small-title">Message to {partnerName}</h1>

        <div className="stack small-gap">
          <h2>Channel</h2>
          <div className="row">
            {["Email", "WhatsApp", "LinkedIn"].map(item => (
              <button key={item}
                className={`chip ${channel === item ? "on" : ""}`}
                onClick={() => setChannel(item)}>
                {item}
              </button>
            ))}
          </div>
        </div>

        <div className="stack small-gap">
          <h2>Language</h2>
          <div className="row">
            {["EN", "AR"].map(item => (
              <button key={item}
                className={`chip ${language === item ? "on" : ""}`}
                onClick={() => setLanguage(item)}>
                {item}
              </button>
            ))}
          </div>
        </div>

        <div className="stack small-gap">
          <h2>Tone</h2>
          <div className="row">
            {["Formal", "Friendly", "Casual"].map(item => (
              <button key={item}
                className={`chip ${tone === item ? "on" : ""}`}
                onClick={() => setTone(item)}>
                {item}
              </button>
            ))}
          </div>
        </div>

        <textarea
          className="field message-editor"
          dir={language === "AR" ? "rtl" : "ltr"}
          value={message}
          onChange={e => setMessage(e.target.value)}
        />

        <div className="row">
          <button className="btn pri" onClick={copyMessage}>
            {copied ? "Copied ✓" : "Copy"}
          </button>

          <button className="btn" onClick={() => {
            setMessage("");
            setCopied(false);
          }}>
            Clear
          </button>
        </div>

        <div className="glass note">
          Channel, language and tone are currently interface settings.
          Actual AI-generated translations and tone adjustments require
          the backend integration.
        </div>
      </div>

      <div className="stack">
        <div className="glass">
          <h2>Contact</h2>
          <div className="kv">
            <span>Email</span>
            <span>{partner?.email || "Not available"}</span>
          </div>
          <div className="kv">
            <span>Phone</span>
            <span>{partner?.phone || "Not available"}</span>
          </div>
        </div>

        <div className="glass stack">
          <h2>Follow-up</h2>
          <input type="date" className="field" />
          <label className="checkbox">
            <input type="checkbox" />
            Remind me
          </label>
        </div>

        <div className="glass stack">
          <h2>Before you send</h2>
          {[
            "Name is correct",
            "Offer is clear",
            "Next step is clear"
          ].map(item => (
            <label className="checkbox" key={item}>
              <input type="checkbox" />
              {item}
            </label>
          ))}
        </div>
      </div>
    </div>
  );
}

export default AllOutreach;
