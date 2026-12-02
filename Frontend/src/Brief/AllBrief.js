import React, { useEffect, useState } from "react";
import { criteria, calculateScore } from "../Data/mockData";
import { getPartnerBrief } from "../Data/agentService";

import PartnerHeader from "./PartnerHeader";
import FitAnalysis from "./FitAnalysis";
import StartPlan from "./StartPlan";
import ContactCard from "./ContactCard";
import ThirtyDayPlan from "./ThirtyDayPlan";
import KPIsAndRisks from "./KPIsAndRisks";

function AllBrief({
    partner,
    weights,
    sessionId,
    setActivePage,
    updatePartnerStatus
}) {
    const [brief, setBrief] = useState(null);
    const [briefLoading, setBriefLoading] = useState(false);
    const [briefError, setBriefError] = useState("");

    useEffect(() => {
        if (!partner?.id || !sessionId) {
            setBrief(null);
            setBriefError("");
            setBriefLoading(false);
            return;
        }

        let cancelled = false;

        async function loadBrief() {
            setBrief(null);
            setBriefError("");
            setBriefLoading(true);

            try {
                const result = await getPartnerBrief(
                    sessionId,
                    partner.company_id ?? partner.id
                );

                if (!cancelled) {
                    setBrief(result);
                }
            } catch (error) {
                if (!cancelled) {
                    setBriefError(
                        error.message ||
                        "Unable to load the collaboration brief."
                    );
                }
            } finally {
                if (!cancelled) {
                    setBriefLoading(false);
                }
            }
        }

        loadBrief();

        return () => {
            cancelled = true;
        };
    }, [partner?.id, partner?.company_id, sessionId]);

    if (!partner) {
        return (
            <div className="glass">
                <h2>No partner selected</h2>

                <button
                    className="btn pri"
                    onClick={() => setActivePage("shortlist")}
                >
                    Go to shortlist
                </button>
            </div>
        );
    }

    const briefPartner = {
        ...partner,
        ...(brief?.partner || {}),
        id: partner.id,
        score:
            typeof brief?.score === "number"
                ? brief.score
                : partner.score,
        breakdown: brief?.breakdown ?? partner.breakdown,
        description:
            brief?.decision?.reasons?.join(" ") ||
            partner.description ||
            partner.reason,
        email:
            brief?.contact?.email ??
            partner.email,
        phone:
            brief?.contact?.phone ??
            partner.phone
    };

    const score =
        typeof brief?.score === "number"
            ? brief.score
            : typeof partner.score === "number"
                ? partner.score
                : calculateScore(partner, weights);

    const collaborationIdeas =
        partner.collaborationIdeas ??
        partner.collaboration_ideas ??
        [];

    const firstMessage =
        partner.firstMessage ??
        partner.first_message ??
        "";

    const reason =
        partner.description ??
        partner.reason ??
        "Potential collaboration partner.";

    const handleCopyMessage = async () => {
        if (!firstMessage) return;

        try {
            await navigator.clipboard.writeText(firstMessage);
            alert("Message copied successfully!");
        } catch (error) {
            console.error("Failed to copy message:", error);
            alert("Could not copy the message.");
        }
    };

    return (
        <div className="page-grid brief-layout">
            <div className="stack">
                <PartnerHeader
                    partner={briefPartner}
                    score={score}
                />

                {briefLoading && (
                    <div className="glass" role="status">
                        Loading collaboration analysis...
                    </div>
                )}

                {briefError && (
                    <div className="glass" role="alert">
                        <h3>Unable to load live analysis</h3>
                        <p>{briefError}</p>
                        <button
                            type="button"
                            className="btn"
                            onClick={() => setBriefError("")}
                        >
                            Dismiss
                        </button>
                    </div>
                )}

                <div className="glass stack">
                    <h2>Why This Partner?</h2>
                    <p>
                        {brief?.decision?.reasons?.length
                            ? brief.decision.reasons.join(" ")
                            : reason}
                    </p>

                    {brief?.decision?.label && (
                        <p>
                            <strong>Decision:</strong>{" "}
                            {brief.decision.label}
                        </p>
                    )}
                </div>

                <FitAnalysis
                    partner={briefPartner}
                    weights={weights}
                    criteria={criteria}
                />

                <div className="glass stack">
                    <h2>Collaboration Ideas</h2>

                    {collaborationIdeas.length > 0 ? (
                        <ol>
                            {collaborationIdeas.map((idea, index) => (
                                <li key={`${index}-${idea}`}>
                                    {idea}
                                </li>
                            ))}
                        </ol>
                    ) : (
                        <p>
                            No collaboration ideas are available for this partner.
                        </p>
                    )}
                </div>

                <StartPlan
                    plan={brief?.how_to_start}
                    loading={briefLoading}
                />
            </div>

            <div className="stack">
                <ContactCard
                    partner={briefPartner}
                    setActivePage={setActivePage}
                    updatePartnerStatus={updatePartnerStatus}
                />

                <div className="glass stack">
                    <div className="row between">
                        <h2>First Outreach Message</h2>

                        <button
                            type="button"
                            className="btn"
                            onClick={handleCopyMessage}
                            disabled={!firstMessage}
                        >
                            Copy Message
                        </button>
                    </div>

                    {firstMessage ? (
                        <p style={{ whiteSpace: "pre-wrap" }}>
                            {firstMessage}
                        </p>
                    ) : (
                        <p>
                            No outreach message is available for this partner.
                        </p>
                    )}
                </div>

                <ThirtyDayPlan
                    plan={brief?.plan_30_days}
                    loading={briefLoading}
                />

                <KPIsAndRisks
                    kpis={brief?.kpis}
                    risks={brief?.risks}
                    loading={briefLoading}
                />
            </div>
        </div>
    );
}

export default AllBrief;
