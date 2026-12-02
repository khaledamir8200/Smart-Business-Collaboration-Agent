import React from "react";

function StartPlan({ plan, loading = false }) {
    return (
        <div className="glass">
            <h2>How to start</h2>

            {loading && !plan ? (
                <p>Generating a starting plan...</p>
            ) : typeof plan === "string" && plan.trim() ? (
                <p style={{ whiteSpace: "pre-wrap" }}>{plan}</p>
            ) : (
                <p>
                    No starting plan is available for this partner yet.
                </p>
            )}
        </div>
    );
}

export default StartPlan;
