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
        <div id="cards" className="stack">
            {partners.map((partner, index) => (
                <PartnerCard
                    key={partner.id}
                    partner={partner}
                    index={index}
                    isSaved={saved.includes(String(partner.id))}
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
    );
}

export default PartnerList;