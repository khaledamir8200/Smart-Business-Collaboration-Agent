import React from "react";

function PartnerBenefits({ partner }) {
    const youGain =
        partner?.youGain ??
        partner?.you_gain ??
        "Potential access to new customers and growth opportunities.";

    const theyGain =
        partner?.theyGain ??
        partner?.they_gain ??
        "Potential mutual business growth.";

    return (
        <div className="grid-two">
            <div className="glass">
                <h2>You gain</h2>
                <p>{youGain}</p>
            </div>

            <div className="glass">
                <h2>They gain</h2>
                <p>{theyGain}</p>
            </div>
        </div>
    );
}

export default PartnerBenefits;