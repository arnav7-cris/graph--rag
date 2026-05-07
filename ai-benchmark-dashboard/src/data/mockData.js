// Mock benchmark data for demonstration
export const mockBenchmarkData = {
  llm: {
    response: "Based on general knowledge, the patient should take their medication as prescribed. Please consult with a healthcare provider for specific advice.",
    metrics: {
      promptTokens: 150,
      completionTokens: 45,
      totalTokens: 195,
      responseTime: 2.3,
      cost: 0.024,
      accuracy: 0.75,
      bertScore: 0.82,
      judgeVerdict: "Limited"
    }
  },
  basicRag: {
    response: "According to the retrieved medical information, the patient with hypertension should continue their current medication regimen. The standard care plan recommends monitoring blood pressure regularly and following up with their primary care physician.",
    metrics: {
      promptTokens: 120,
      completionTokens: 38,
      totalTokens: 158,
      responseTime: 1.8,
      cost: 0.018,
      accuracy: 0.82,
      bertScore: 0.88,
      judgeVerdict: "Adequate"
    }
  },
  graphRag: {
    response: "Through multi-hop reasoning across the patient's medical graph: Patient A (diagnosed with hypertension) → connected to Medication X → has known interactions with current prescriptions → requires dose adjustment per nursing care protocol. Additionally, the patient's recent lab results indicate potassium levels that contraindicate certain combinations. Recommended action: Consult cardiologist for medication review, implement home blood pressure monitoring protocol, and schedule follow-up within 7 days.",
    metrics: {
      promptTokens: 95,
      completionTokens: 42,
      totalTokens: 137,
      responseTime: 1.2,
      cost: 0.015,
      accuracy: 0.95,
      bertScore: 0.94,
      judgeVerdict: "Excellent"
    }
  }
};

export const tokenAnalyticsData = [
  { query: 'Hypertension Management', llm: 195, basicRag: 158, graphRag: 137 },
  { query: 'Drug Interaction Check', llm: 182, basicRag: 145, graphRag: 128 },
  { query: 'Care Plan Recommendation', llm: 201, basicRag: 168, graphRag: 142 },
  { query: 'Multi-Condition Analysis', llm: 225, basicRag: 189, graphRag: 156 },
  { query: 'Emergency Protocol', llm: 178, basicRag: 152, graphRag: 134 },
];

export const latencyData = [
  { pipeline: 'LLM Only', time: 2.3, color: '#666' },
  { pipeline: 'Basic RAG', time: 1.8, color: '#ffa500' },
  { pipeline: 'GraphRAG', time: 1.2, color: '#00ff00' },
];

export const costData = [
  { name: 'LLM Only', value: 0.024, color: '#666' },
  { name: 'Basic RAG', value: 0.018, color: '#ffa500' },
  { name: 'GraphRAG', value: 0.015, color: '#00ff00' },
];

export const insights = [
  {
    type: 'efficiency',
    title: 'Token Reduction',
    value: '37%',
    description: 'GraphRAG uses 37% fewer tokens than LLM Only',
    trend: 'up'
  },
  {
    type: 'performance',
    title: 'Response Time',
    value: '48%',
    description: '48% faster response with GraphRAG',
    trend: 'up'
  },
  {
    type: 'accuracy',
    title: 'Accuracy Improvement',
    value: '27%',
    description: '27% higher accuracy score',
    trend: 'up'
  },
  {
    type: 'cost',
    title: 'Cost Efficiency',
    value: '2.3x',
    description: '2.3x better performance per dollar',
    trend: 'up'
  }
];