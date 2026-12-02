const API_URL =
    process.env.REACT_APP_API_URL || "http://localhost:5284";

const SEARCH_URL = `${API_URL}/api/Collaboration/search`;

async function sendToAgent(message, sessionId) {
    let response;

    try {
        response = await fetch(SEARCH_URL, {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify({
                sessionId,
                message
            })
        });
    } catch (error) {
        throw new Error(
            "Unable to connect to the backend. Check that the API is running and the network or CORS settings allow the request."
        );
    }

    const responseText = await response.text();

    let data = null;

    if (responseText.trim()) {
        try {
            data = JSON.parse(responseText);
        } catch {
            data = null;
        }
    }

    if (!response.ok) {
        const errorMessage =
            data?.message ||
            data?.error ||
            `The server returned an error (HTTP ${response.status}).`;

        throw new Error(errorMessage);
    }

    if (data === null) {
        throw new Error(
            "The backend returned an empty response or invalid JSON."
        );
    }

    return data;
}

export async function findPartners(businessData, sessionId) {
    const message = [
        "Analyze my business and find suitable collaboration partners.",
        `Business description: ${businessData.description}`,
        `Website: ${businessData.website || "Not provided"}`,
        `Main goal: ${businessData.goal}`,
        `Budget: ${businessData.budget}`,
        `Preferred cities: ${businessData.cities || "Any"}`
    ].join("\n");

    return sendToAgent(message, sessionId);
}

export async function refinePartners(message, sessionId) {
    return sendToAgent(message, sessionId);
}

export async function getPartnerBrief(sessionId, partnerId, language = "en") {
    let response;

    try {
        response = await fetch(`${API_URL}/api/Collaboration/brief`, {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify({
                sessionId,
                partnerId: String(partnerId),
                language
            })
        });
    } catch (error) {
        throw new Error(
            "Unable to connect to the backend while loading the collaboration brief."
        );
    }

    const responseText = await response.text();

    let data = null;

    if (responseText.trim()) {
        try {
            data = JSON.parse(responseText);
        } catch {
            data = null;
        }
    }

    if (!response.ok) {
        throw new Error(
            data?.message ||
            data?.detail ||
            data?.error ||
            `Failed to load collaboration brief (HTTP ${response.status}).`
        );
    }

    if (data === null) {
        throw new Error(
            "The backend returned an empty response or invalid JSON for the collaboration brief."
        );
    }

    return data;
}
