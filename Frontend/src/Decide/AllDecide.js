
import React from "react";
import { calculateScore, criteria } from "../Data/mockData";

import Recommendation from "./Recommendation";
import PriorityMatrix from "./PriorityMatrix";
import PartnerComparison from "./PartnerComparison";
import WeightAdjuster from "./WeightAdjuster";

function AllDecide({ partners, weights, setWeights }) {
  const ranked = partners
    .map((p) => ({
      ...p,
      score: calculateScore(p, weights)
    }))
    .sort((a, b) => b.score - a.score);

  const updateWeight = (index, value) => {
    setWeights((prev) =>
      prev.map((w, i) =>
        i === index ? Number(value) : w
      )
    );
  };

  return (
    <div className="stack">

      <Recommendation ranked={ranked} />

      <div className="page-grid two-columns">
        <PriorityMatrix ranked={ranked} />

        <PartnerComparison ranked={ranked} />
      </div>

      <WeightAdjuster
        criteria={criteria}
        weights={weights}
        updateWeight={updateWeight}
      />

    </div>
  );
}

export default AllDecide;
