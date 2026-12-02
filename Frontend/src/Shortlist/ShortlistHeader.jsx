import React from "react";

function ShortlistHeader({ searchFilters }) {
  const cities = Array.isArray(searchFilters?.cities)
    ? searchFilters.cities
    : [];

  const industries = Array.isArray(searchFilters?.industries)
    ? searchFilters.industries
    : [];

  const cityLabel =
    searchFilters?.city_filter && cities.length > 0
      ? cities
          .map((city) =>
            city
              .split(" ")
              .map(
                (word) =>
                  word.charAt(0).toUpperCase() + word.slice(1)
              )
              .join(" ")
          )
          .join(", ")
      : "Any";

  const industryLabels = {
    photography: "Photography",
    printing: "Printing",
    digital_marketing: "Digital Marketing",
    influencer_marketing: "Influencer Marketing",
    events: "Events",
    coworking: "Coworking",
    logistics: "Logistics",
    fitness: "Fitness",
    food_beverage: "Food & Beverage",
    fashion: "Fashion",
  };

    const industryLabel =
        searchFilters?.strict_industries && industries.length > 0
            ? industries
                .map((industry) => industryLabels[industry] ?? industry)
                .join(", ")
            : "Any";

  return (
    <div className="row between">
      <div className="row" style={{ gap: "8px", flexWrap: "wrap" }}>
        <span className="chip">City: {cityLabel}</span>

        <span className="chip">Industry: {industryLabel}</span>

        <span className="chip">Min score: 50</span>
      </div>

      <button className="btn">Compare (2)</button>
    </div>
  );
}

export default ShortlistHeader;
