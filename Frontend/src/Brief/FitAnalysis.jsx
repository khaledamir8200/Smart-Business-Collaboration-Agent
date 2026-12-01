import React from "react";

function FitAnalysis({ partner, weights = [], criteria = [] }) {
  const breakdown = partner?.breakdown;

  const aiScores = breakdown
    ? [
        breakdown.industry_fit,
        breakdown.audience_overlap,
        breakdown.same_city,
        breakdown.mutual_needs,
        breakdown.similar_size
      ].map((score) => Number(score) || 0)
    : null;

  const hasAiBreakdown = Array.isArray(aiScores);

  const scores = hasAiBreakdown
    ? aiScores
    : Array.isArray(partner?.scores)
      ? partner.scores
      : [];

  return (
    <div className="glass stack">
      <h2>Fit analysis</h2>

      {criteria.map((criterion, index) => {
        const score = Number(scores[index]) || 0;
        const weight = Number(weights[index]) || 0;

        const earnedPoints = hasAiBreakdown
          ? score
          : score * weight;

        const percentage = hasAiBreakdown
          ? (weight > 0 ? (score / weight) * 100 : 0)
          : score * 100;

        return (
          <div key={criterion}>
            <div className="row between">
              <span>{criterion}</span>

              <span>
                {Math.round(earnedPoints * 10) / 10}/{" "}
                {weight}
              </span>
            </div>

            <div className="meter">
              <b
                style={{
                  width: `${
    Math.max(
        0,
        Math.min(100, percentage)
    )
}% `
                }}
              />
            </div>
          </div>
        );
      })}
    </div>
  );
}

export default FitAnalysis;
