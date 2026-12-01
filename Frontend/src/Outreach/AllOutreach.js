
import React, { useState, useEffect } from "react";

import MessageSettings from "./MessageSettings";
import MessageEditor from "./MessageEditor";
import ContactInfo from "./ContactInfo";
import FollowUp from "./FollowUp";
import SendChecklist from "./SendChecklist";

function AllOutreach({ partner, businessData }) {
  const [channel, setChannel] = useState("Email");
  const [language, setLanguage] = useState("EN");
  const [tone, setTone] = useState("Friendly");
  const [copied, setCopied] = useState(false);
  const [message, setMessage] = useState("");

  const partnerName = partner?.name || "Partner";
  const businessName = "our business";

  useEffect(() => {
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

  const clearMessage = () => {
    setMessage("");
    setCopied(false);
  };

  return (
    <div className="page-grid two-columns">

      <div className="glass stack">
        <h1 className="small-title">Message to {partnerName}</h1>

        <MessageSettings
          channel={channel}
          setChannel={setChannel}
          language={language}
          setLanguage={setLanguage}
          tone={tone}
          setTone={setTone}
        />

        <MessageEditor
          message={message}
          setMessage={setMessage}
          language={language}
          copied={copied}
          onCopy={copyMessage}
          onClear={clearMessage}
        />

        <div className="glass note">
          Channel, language and tone are currently interface settings.
          Actual AI-generated translations and tone adjustments require
          the backend integration.
        </div>
      </div>

      <div className="stack">

        <ContactInfo partner={partner} />

        <FollowUp />

        <SendChecklist />

      </div>

    </div>
  );
}

export default AllOutreach;
