const API_URL =
    process.env.REACT_APP_API_URL || "http://localhost:5284";

const SEARCH_URL = `${API_URL}/api/Collaboration/search`;

async function sendToAgent(message, sessionId) {
    const response = await fetch(SEARCH_URL, {
        method: "POST",
        headers: {
            "Content-Type": "application/json"
        },
        body: JSON.stringify({
            sessionId,
            message
        })
    });

    const data = await response.json();

    if (!response.ok) {
        throw new Error(
            data.message || "Unable to communicate with the AI agent."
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