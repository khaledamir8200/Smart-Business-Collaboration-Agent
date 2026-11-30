
const API_URL = process.env.REACT_APP_API_URL || "http://localhost:8000";

export const findPartners = async (businessData) => {
  const response = await fetch(`${API_URL}/partners`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json"
    },
    body: JSON.stringify(businessData)
  });

  if (!response.ok) {
    throw new Error("Unable to find partners");
  }

  return response.json();
};

export const refinePartners = async (message, currentResults) => {
  const response = await fetch(`${API_URL}/partners/refine`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json"
    },
    body: JSON.stringify({
      message,
      currentResults
    })
  });

  if (!response.ok) {
    throw new Error("Unable to refine partners");
  }

  return response.json();
};

export const generateOutreach = async (partner, preferences) => {
  const response = await fetch(`${API_URL}/outreach`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json"
    },
    body: JSON.stringify({ partner, preferences })
  });

  if (!response.ok) {
    throw new Error("Unable to generate outreach");
  }

  return response.json();
};
