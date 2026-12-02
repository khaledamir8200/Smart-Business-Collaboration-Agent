import React from "react";

function ThirtyDayPlan({ plan, loading = false }) {
    const validPlan = Array.isArray(plan) ? plan : [];

    return (
        <div className="glass">
            <h2>30-day plan</h2>

            {loading && validPlan.length === 0 ? (
                <p>Loading your collaboration plan...</p>
            ) : validPlan.length > 0 ? (
                validPlan.map((item, index) => {
                    const week = item.week ?? `Week ${index + 1}`;
                    const title = item.title ?? "Collaboration task";
                    const actions = Array.isArray(item.actions)
                        ? item.actions
                        : [];

                    return (
                        <div
                            className="kv"
                            key={`${week}-${index}`}
                        >
                            <div>
                                <strong>{week}: {title}</strong>

                                {actions.length > 0 && (
                                    <ul>
                                        {actions.map((action, actionIndex) => (
                                            <li key={actionIndex}>
                                                {action}
                                            </li>
                                        ))}
                                    </ul>
                                )}
                            </div>
                        </div>
                    );
                })
            ) : (
                <p>
                    No 30-day plan is available for this partner.
                </p>
            )}
        </div>
    );
}

export default ThirtyDayPlan;
