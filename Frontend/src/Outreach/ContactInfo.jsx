
import React from "react";

function ContactInfo({ partner }) {
  return (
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
  );
}

export default ContactInfo;
