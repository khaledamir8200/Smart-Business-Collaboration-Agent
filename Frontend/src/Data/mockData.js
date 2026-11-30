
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
  const totalWeight = weights.reduce((sum, value) => sum + value, 0);

  if (totalWeight === 0) return 0;

  const score = partner.scores.reduce(
    (sum, value, index) => sum + value * weights[index],
    0
  );

  return (score / totalWeight) * 100;
};
