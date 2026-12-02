import React from "react";

function KPIsAndRisks({
    kpis,
    risks,
    loading = false
}) {
    const validKpis = Array.isArray(kpis) ? kpis : [];
    const validRisks = Array.isArray(risks) ? risks : [];

    return (
        <div className="glass">
            <h2>KPIs and risks</h2>

            <h3>Key Performance Indicators</h3>

            {loading && validKpis.length === 0 ? (
                <p>Loading performance indicators...</p>
            ) : validKpis.length > 0 ? (
                <ul>
                    {validKpis.map((kpi, index) => (
                        <li key={`${kpi.name ?? "kpi"}-${index}`}>
                            <strong>{kpi.name ?? "KPI"}</strong>

                            {kpi.how_to_measure && (
                                <p>{kpi.how_to_measure}</p>
                            )}
                        </li>
                    ))}
                </ul>
            ) : (
                <p>No KPIs are available for this collaboration yet.</p>
            )}

            <h3>Risks and Mitigation</h3>

            {loading && validRisks.length === 0 ? (
                <p>Loading risk analysis...</p>
            ) : validRisks.length > 0 ? (
                <ul>
                    {validRisks.map((item, index) => (
                        <li key={`${item.risk ?? "risk"}-${index}`}>
                            <strong>{item.risk ?? "Potential risk"}</strong>

                            {item.mitigation && (
                                <p>
                                    <strong>Mitigation:</strong>{" "}
                                    {item.mitigation}
                                </p>
                            )}
                        </li>
                    ))}
                </ul>
            ) : (
                <p>No risks are available for this collaboration yet.</p>
            )}
        </div>
    );
}

export default KPIsAndRisks;
