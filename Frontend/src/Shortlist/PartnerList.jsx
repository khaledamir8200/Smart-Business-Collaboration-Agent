
import React from "react";
import PartnerCard from "./PartnerCard";

function PartnerList({
  partners,
  saved,
  onOpenBrief,
  onSave,
  onDismiss
}) {
  return (
    <>
      <div id="cards" className="stack">
        {partners.slice(0, 3).map((partner, index) => (
          <PartnerCard
            key={partner.id}
            partner={partner}
            index={index}
            isSaved={saved.includes(partner.id)}
            onOpenBrief={() => onOpenBrief(partner)}
            onSave={() => onSave(partner.id)}
            onDismiss={() => onDismiss(partner.id)}
          />
        ))}

        {partners.length === 0 && (
          <div className="glass">
            No partners available.
          </div>
        )}
      </div>

      {partners.length > 3 && (
        <p>{partners.length - 3} more partners below</p>
      )}
    </>
  );
}

export default PartnerList;
