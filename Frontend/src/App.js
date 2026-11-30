
import React, { useState } from "react";
import "./App.css";

import Navbar from "./Components/Navbar";

import AllOnboard from "./Onboard/AllOnboard";
import AllDiscover from "./Discover/AllDiscover";
import AllShortlist from "./Shortlist/AllShortList";
import AllBrief from "./Brief/AllBrief";
import AllDecide from "./Decide/AllDecide";
import AllOutreach from "./Outreach/AllOutreach";
import AllTrack from "./Track/AllTrack";
import AllSettings from "./Settings/AllSettings";

import {
  initialPartners,
  initialWeights
} from "./Data/mockData";

function App() {
  const [activePage, setActivePage] = useState("onboard");

  const [partners, setPartners] = useState(initialPartners);
  const [weights, setWeights] = useState(initialWeights);

  const [selectedPartner, setSelectedPartner] = useState(initialPartners[0]);

  const [businessData, setBusinessData] = useState({
    description: "",
    website: "",
    goal: "Reach",
    budget: "Medium",
    cities: ""
  });

  const [loading, setLoading] = useState(false);

  const handleFindPartners = () => {
    setLoading(true);
    setActivePage("discover");

    // Temporary mock discovery.
    // Replace this with the real AI agent API call later.
    setTimeout(() => {
      setLoading(false);
    }, 1200);
  };

  const updatePartnerStatus = (id, status) => {
    setPartners(prev =>
      prev.map(partner =>
        partner.id === id
          ? { ...partner, status }
          : partner
      )
    );
  };

  const renderPage = () => {
    switch (activePage) {
      case "onboard":
        return (
          <AllOnboard
            businessData={businessData}
            setBusinessData={setBusinessData}
            onFindPartners={handleFindPartners}
          />
        );

      case "discover":
        return (
          <AllDiscover
            businessData={businessData}
            onViewResults={() => setActivePage("shortlist")}
          />
        );

      case "shortlist":
        return (
          <AllShortlist
            partners={partners}
            weights={weights}
            setSelectedPartner={setSelectedPartner}
            setActivePage={setActivePage}
          />
        );

      case "brief":
        return (
          <AllBrief
            partner={selectedPartner}
            weights={weights}
            setActivePage={setActivePage}
            updatePartnerStatus={updatePartnerStatus}
          />
        );

      case "decide":
        return (
          <AllDecide
            partners={partners}
            weights={weights}
            setWeights={setWeights}
          />
        );

      case "outreach":
        return (
          <AllOutreach
            partner={selectedPartner}
            businessData={businessData}
          />
        );

      case "track":
        return (
          <AllTrack
            partners={partners}
            updatePartnerStatus={updatePartnerStatus}
          />
        );

      case "settings":
        return (
          <AllSettings
            weights={weights}
            setWeights={setWeights}
          />
        );

      default:
        return <AllOnboard
          businessData={businessData}
          setBusinessData={setBusinessData}
          onFindPartners={handleFindPartners}
        />;
    }
  };

  return (
    <div className="app">
      <div className="bg">
        <i></i>
        <i></i>
        <i></i>
      </div>

      <Navbar
        activePage={activePage}
        setActivePage={setActivePage}
      />

      <main className="main-content">
        {loading && (
          <div className="loading-message">
            Preparing partner discovery...
          </div>
        )}

        {renderPage()}
      </main>
    </div>
  );
}

export default App;
