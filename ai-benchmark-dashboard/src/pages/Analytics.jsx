import { motion } from 'framer-motion';
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, BarChart, Bar, PieChart, Pie, Cell } from 'recharts';
import styles from './Analytics.module.css';

const Analytics = () => {
  // Mock data for charts
  const tokenData = [
    { name: 'Query 1', llm: 150, basicRag: 120, graphRag: 95 },
    { name: 'Query 2', llm: 145, basicRag: 118, graphRag: 92 },
    { name: 'Query 3', llm: 152, basicRag: 125, graphRag: 98 },
    { name: 'Query 4', llm: 148, basicRag: 122, graphRag: 94 },
    { name: 'Query 5', llm: 155, basicRag: 128, graphRag: 99 },
  ];

  const latencyData = [
    { name: 'LLM Only', time: 2.3 },
    { name: 'Basic RAG', time: 1.8 },
    { name: 'GraphRAG', time: 1.2 },
  ];

  const costData = [
    { name: 'LLM Only', value: 0.02, color: '#666' },
    { name: 'Basic RAG', value: 0.015, color: '#ffa500' },
    { name: 'GraphRAG', value: 0.012, color: '#00ff00' },
  ];

  return (
    <div className={styles.analytics}>
      <motion.div 
        className={styles.header}
        initial={{ opacity: 0, y: -30 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.6 }}
      >
        <h1>Analytics Dashboard</h1>
        <p>Detailed performance metrics and comparisons</p>
      </motion.div>

      <div className={styles.grid}>
        <motion.div 
          className={styles.panel}
          initial={{ opacity: 0, x: -30 }}
          animate={{ opacity: 1, x: 0 }}
          transition={{ duration: 0.6, delay: 0.1 }}
        >
          <h2>Token Analytics</h2>
          <ResponsiveContainer width="100%" height={300}>
            <LineChart data={tokenData}>
              <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.1)" />
              <XAxis dataKey="name" stroke="rgba(255,255,255,0.7)" />
              <YAxis stroke="rgba(255,255,255,0.7)" />
              <Tooltip 
                contentStyle={{ 
                  background: 'rgba(11,15,25,0.9)', 
                  border: '1px solid rgba(255,255,255,0.1)',
                  borderRadius: '8px'
                }}
              />
              <Line type="monotone" dataKey="llm" stroke="#666" strokeWidth={2} />
              <Line type="monotone" dataKey="basicRag" stroke="#ffa500" strokeWidth={2} />
              <Line type="monotone" dataKey="graphRag" stroke="#00ff00" strokeWidth={3} />
            </LineChart>
          </ResponsiveContainer>
        </motion.div>

        <motion.div 
          className={styles.panel}
          initial={{ opacity: 0, x: 30 }}
          animate={{ opacity: 1, x: 0 }}
          transition={{ duration: 0.6, delay: 0.2 }}
        >
          <h2>Latency Analytics</h2>
          <ResponsiveContainer width="100%" height={300}>
            <BarChart data={latencyData}>
              <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.1)" />
              <XAxis dataKey="name" stroke="rgba(255,255,255,0.7)" />
              <YAxis stroke="rgba(255,255,255,0.7)" />
              <Tooltip 
                contentStyle={{ 
                  background: 'rgba(11,15,25,0.9)', 
                  border: '1px solid rgba(255,255,255,0.1)',
                  borderRadius: '8px'
                }}
              />
              <Bar dataKey="time" fill="#00ffff" />
            </BarChart>
          </ResponsiveContainer>
        </motion.div>

        <motion.div 
          className={styles.panel}
          initial={{ opacity: 0, y: 30 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.6, delay: 0.3 }}
        >
          <h2>Advanced Analytics</h2>
          <div className={styles.advancedGrid}>
            <div className={styles.chart}>
              <h3>Cost Comparison</h3>
              <ResponsiveContainer width="100%" height={200}>
                <PieChart>
                  <Pie
                    data={costData}
                    cx="50%"
                    cy="50%"
                    innerRadius={40}
                    outerRadius={80}
                    paddingAngle={5}
                    dataKey="value"
                  >
                    {costData.map((entry, index) => (
                      <Cell key={`cell-${index}`} fill={entry.color} />
                    ))}
                  </Pie>
                  <Tooltip />
                </PieChart>
              </ResponsiveContainer>
            </div>
            
            <div className={styles.metrics}>
              <div className={styles.metric}>
                <h4>Efficiency Score</h4>
                <div className={styles.score}>95%</div>
              </div>
              <div className={styles.metric}>
                <h4>Improvement</h4>
                <div className={styles.score}>+27%</div>
              </div>
            </div>
          </div>
        </motion.div>
      </div>
    </div>
  );
};

export default Analytics;