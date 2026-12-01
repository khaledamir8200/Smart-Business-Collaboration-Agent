import React, { useState } from "react";
import { findPartners, refinePartners } from "./Data/agentService";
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
  const [aiResponse, setAiResponse] = useState(null);
  const [sessionId] = useState(() => crypto.randomUUID());
  const [error, setError] = useState("");

  // Initial partner discovery.
  const handleFindPartners = async () => {
    setLoading(true);
    setError("");
    setAiResponse(null);
    setActivePage("discover");

    try {
      const result = await findPartners(businessData, sessionId);

      setAiResponse(result);
    } catch (err) {
      setError(err.message || "Something went wrong.");
    } finally {
      setLoading(false);
    }
  };

  // Send a follow-up message to refine partner discovery.
  const handleRefinePartners = async (message) => {
    setLoading(true);
    setError("");

    try {
      const result = await refinePartners(message, sessionId);

      setAiResponse(result);
    } catch (err) {
      setError(
        err.message || "Unable to communicate with the AI agent."
      );
    } finally {
      setLoading(false);
    }
  };

  // Update the status of a selected partner.
  const updatePartnerStatus = (id, status) => {
    setPartners((prev) =>
      prev.map((partner) =>
        String(partner.id) === String(id)
          ? { ...partner, status }
          : partner
      )
    );

    setAiResponse((prev) => {
      if (!prev || !Array.isArray(prev.recommendations)) {
        return prev;
      }

      return {
        ...prev,
        recommendations: prev.recommendations.map((partner) =>
          String(partner.company_id ?? partner.id) === String(id)
            ? { ...partner, status }
            : partner
        )
      };
    });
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
            aiResponse={aiResponse}
            sessionId={sessionId}
            error={error}
            sending={loading}
            onSendMessage={handleRefinePartners}
            onViewResults={() => setActivePage("shortlist")}
          />
        );

      case "shortlist":
        return (
          <AllShortlist
            partners={partners}
            weights={weights}
            aiResponse={aiResponse}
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
            partners={[
              ...partners,
              ...(aiResponse?.recommendations || [])
                .filter((partner) => partner.status)
                .map((partner) => ({
                  ...partner,
                  id: partner.company_id ?? partner.id
                }))
            ]}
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
        return (
          <AllOnboard
            businessData={businessData}
            setBusinessData={setBusinessData}
            onFindPartners={handleFindPartners}
          />
        );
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
