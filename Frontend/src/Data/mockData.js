
export const initialPartners = [
  {
    id: 1,
    name: "Pixel Lens Studio",
    industry: "Photography",
    city: "Cairo",
    size: "Small",
    description: "Fashion photography studio whose audience matches yours.",
    youGain: "Lookbook and reels",
    theyGain: "Fashion clients",
    scores: [1, 1, 1, 0.25, 1],
    effort: 0.12,
    impact: 0.78,
    email: "hello@pixellens.example",
    phone: null,
    status: "Contacted"
  },
  {
    id: 2,
    name: "BoostUp Digital",
    industry: "Digital Marketing",
    city: "Cairo",
    size: "Small",
    description: "Gen Z social agency looking for brand clients.",
    youGain: "Campaign reach",
    theyGain: "New brand client",
    scores: [0.96, 1, 1, 0.4, 0.8],
    effort: 0.2,
    impact: 0.55,
    email: "contact@boostup.example",
    phone: null,
    status: "Contacted"
  },
  {
    id: 3,
    name: "StudentFirst Hub",
    industry: "Events",
    city: "Cairo",
    size: "Small",
    description: "Campus events channel to reach students.",
    youGain: "Student audience",
    theyGain: "Sponsor and merchandise",
    scores: [0.7, 0.8, 1, 0.5, 0.9],
    effort: 0.5,
    impact: 0.4,
    email: "info@studentfirst.example",
    phone: null,
    status: "Replied"
  },
  {
    id: 4,
    name: "Influx Creators",
    industry: "Influencers",
    city: "Cairo",
    size: "Small",
    description: "Creator network covering Gen Z fashion.",
    youGain: "Creator reach",
    theyGain: "Product seeding",
    scores: [0.8, 0.7, 0.6, 0.6, 0.9],
    effort: 0.78,
    impact: 0.22,
    email: "hello@influx.example",
    phone: null,
    status: "Not contacted"
  },
  {
    id: 5,
    name: "Glow Studio",
    industry: "Beauty",
    city: "Giza",
    size: "Small",
    description: "Beauty brand with an overlapping audience.",
    youGain: "Cross-promotion",
    theyGain: "Fashion partner",
    scores: [0.7, 0.6, 0.6, 0.8, 0.7],
    effort: 0.95,
    impact: 0.2,
    email: "hello@glow.example",
    phone: null,
    status: "Not contacted"
  }
];

export const initialWeights = [35, 25, 15, 15, 10];

export const criteria = [
  "Industry fit",
  "Audience overlap",
  "Same city",
  "Mutual needs",
  "Similar size"
];

export const calculateScore = (partner, weights) => {
    if (!partner) return 0;

    if (!Array.isArray(weights) || weights.length === 0) {
        return Number(partner.score) || 0;
    }

    const numericWeights = weights.map(
        (weight) => Math.max(0, Number(weight) || 0)
    );

    const totalWeight = numericWeights.reduce(
        (sum, weight) => sum + weight,
        0
    );

    if (totalWeight === 0) return 0;

    // Preserve compatibility with the original mock data.
    if (Array.isArray(partner.scores)) {
        const weightedScore = partner.scores.reduce(
            (sum, value, index) =>
                sum + (Number(value) || 0) * (numericWeights[index] || 0),
            0
        );

        return (weightedScore / totalWeight) * 100;
    }

    const breakdown = partner.breakdown;

    if (breakdown && typeof breakdown === "object") {
        const criteriaKeys = [
            "industry_fit",
            "audience_overlap",
            "same_city",
            "mutual_needs",
            "similar_size"
        ];

        // Original Python weights used to generate the breakdown.
        const originalWeights = [35, 25, 15, 15, 10];

        const weightedScore = criteriaKeys.reduce(
            (sum, key, index) => {
                const originalWeight = originalWeights[index];
                const newWeight = numericWeights[index] || 0;

                // Recover the raw criterion value before applying its new weight.
                const rawValue =
                    (Number(breakdown[key]) || 0) / originalWeight;

                return sum + rawValue * newWeight;
            },
            0
        );

        return (weightedScore / totalWeight) * 100;
    }

    const backendScore = Number(partner.score);

    return Number.isFinite(backendScore) ? backendScore : 0;
};