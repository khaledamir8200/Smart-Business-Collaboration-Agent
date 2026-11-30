

import React from "react";

const tabs = [
  ["onboard", "Onboard"],
  ["discover", "Discover"],
  ["shortlist", "Shortlist"],
  ["brief", "Brief"],
  ["decide", "Decide"],
  ["outreach", "Outreach"],
  ["track", "Track"],
  ["settings", "Settings"]
];

function Navbar({ activePage, setActivePage }) {
  return (
    <nav className="glass nav">
      <div className="brand">
        <span className="logo"></span>
        Partnership Agent
      </div>

      {tabs.map(([id, name]) => (
        <button
          key={id}
          className={`tab ${activePage === id ? "active" : ""}`}
          onClick={() => setActivePage(id)}
          aria-selected={activePage === id}
        >
          {name}
        </button>
      ))}
    </nav>
  );
}

export default Navbar;
