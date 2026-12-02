import React from "react";

function PriorityMatrix({ ranked }) {
    const getEffort = (partner) => {
        const rawEffort = partner.effort ?? partner.metrics?.effort;

        // No actual effort data available: use a neutral placeholder.
        if (rawEffort === undefined || rawEffort === null || rawEffort === "") {
            return 0.5;
        }

        // Support numeric values from 0 to 1.
        const numericEffort = Number(rawEffort);

        if (Number.isFinite(numericEffort)) {
            return Math.max(0, Math.min(1, numericEffort));
        }

        // Support descriptive effort labels.
        const label = String(rawEffort).toLowerCase();

        if (label === "low") return 0.2;
        if (label === "medium") return 0.5;
        if (label === "high") return 0.8;

        return 0.5;
    };

    const getScore = (partner) => {
        const score = Number(partner.score);

        if (!Number.isFinite(score)) return 0;

        return Math.max(0, Math.min(100, score));
    };

    return (
        <div className="glass">
            <h2>Priority matrix</h2>

            <div className="matrix">
                <span className="matrix-zone">Do first</span>

                {ranked.map((partner, index) => {
                    const effort = getEffort(partner);
                    const score = getScore(partner);

                    return (
                        <div
                            key={partner.id ?? partner.name ?? index}
                            className="matrix-point"
                            title={`${partner.name} | Fit: ${score.toFixed(1)} | Effort: ${partner.effort ?? partner.metrics?.effort ?? "Not available"
                                }`}
                            style={{
                                left: `${effort * 85}%`,
                                top: `${(1 - score / 100) * 85}%`
                            }}
                        >
                            {String.fromCharCode(65 + (index % 26))}
                        </div>
                    );
                })}
            </div>

            <p>Up: Fit score · Right: Effort</p>

            <p>
                Note: Missing effort values are displayed at the midpoint until
                actual effort data becomes available.
            </p>
        </div>
    );
}

export default PriorityMatrix;