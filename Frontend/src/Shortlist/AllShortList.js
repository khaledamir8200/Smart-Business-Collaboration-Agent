import React, { useState } from "react";

import AgentRefinement from "./AgentRefinement";
import ShortlistHeader from "./ShortlistHeader";
import PartnerList from "./PartnerList";

function AllShortlist({
  partners = [],
  weights,
  aiResponse,
  setSelectedPartner,
  setActivePage,
  conversation,
  sending,
  onSendMessage
}) {
  const [saved, setSaved] = useState([]);
  const [dismissed, setDismissed] = useState([]);

  // Prefer actual AI recommendations when available.
  const aiRecommendations = Array.isArray(aiResponse?.recommendations)
    ? aiResponse.recommendations
    : [];

  const sourcePartners =
    aiRecommendations.length > 0
      ? aiRecommendations.map((item) => ({
          ...item,

          // Map the AI response to the fields PartnerCard expects.
          id: String(item.company_id ?? item.id),
          name: item.name ?? item.company_name ?? "Unknown company",
          industry: item.industry ?? "Not specified",
          city: item.city ?? "Not specified",
          size: item.size ?? item.company_size ?? "Not specified",

          // Preserve the score calculated by the AI.
          score: Number(item.score ?? 0),

          // Use AI-provided details where available.
          description:
            item.reason ??
            item.description ??
            "Potential collaboration partner.",

          youGain:
            item.youGain ??
            item.you_gain ??
            "Potential access to new customers and growth opportunities.",

          theyGain:
            item.theyGain ??
            item.they_gain ??
            "Potential mutual business growth.",

          collaborationIdeas:
            item.collaboration_ideas ?? [],

          firstMessage:
            item.first_message ?? ""
        }))
      : partners;

  const results = sourcePartners
    .filter((partner) => !dismissed.includes(String(partner.id)))
    .map((partner) => ({
      ...partner,
      score: Number(
        partner.score ??
        0
      )
    }));

  const handleOpenBrief = (partner) => {
    setSelectedPartner(partner);
    setActivePage("brief");
  };

  const handleSave = (partnerId) => {
    setSaved((prev) => [
      ...new Set([...prev, String(partnerId)])
    ]);
  };

  const handleDismiss = (partnerId) => {
    setDismissed((prev) => [
      ...new Set([...prev, String(partnerId)])
    ]);
  };

  return (
    <div className="grid side">
      <AgentRefinement
  	conversation={conversation}
 	sending={sending}
  	onSendMessage={onSendMessage}
	/>

      <div className="stack">
        <ShortlistHeader />

        {aiRecommendations.length === 0 && (
          <p>
            No AI recommendations are available yet.
            Showing the default partners instead.
          </p>
        )}

        <PartnerList
          partners={results}
          saved={saved}
          onOpenBrief={handleOpenBrief}
          onSave={handleSave}
          onDismiss={handleDismiss}
        />
      </div>
    </div>
  );
}

export default AllShortlist;
