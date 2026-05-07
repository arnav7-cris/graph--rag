import { motion } from 'framer-motion';
import {
  Activity,
  Clock,
  Hash,
  Timer,
  Sparkles,
  Cpu,
  Network,
  Database,
  Send,
} from 'lucide-react';
import {
  ResponsiveContainer,
  LineChart,
  Line,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  BarChart,
  Bar,
  AreaChart,
  Area,
} from 'recharts';
import styles from './Dashboard.module.css';

const Dashboard = () => {
  const tokenTrend = [
    { name: 'Q1', llm: 180, rag: 145, graph: 110 },
    { name: 'Q2', llm: 195, rag: 152, graph: 118 },
    { name: 'Q3', llm: 210, rag: 160, graph: 120 },
    { name: 'Q4', llm: 188, rag: 150, graph: 112 },
    { name: 'Q5', llm: 200, rag: 158, graph: 116 },
  ];

  const latencyData = [
    { name: 'LLM', value: 2.3 },
    { name: 'Basic RAG', value: 1.8 },
    { name: 'GraphRAG', value: 1.2 },
  ];

  const costData = [
    { name: 'LLM', value: 0.024 },
    { name: 'Basic RAG', value: 0.018 },
    { name: 'GraphRAG', value: 0.012 },
  ];

  return (
    <div className={styles.dashboard}>
      <div className={styles.grid}>
        <motion.div
          className={`${styles.card} ${styles.llm}`}
          whileHover={{ y: -6 }}
          transition={{ duration: 0.3 }}
        >
          <div className={styles.cardTop}>
            <div className={styles.cardHeader}>
              <div className={styles.cardTitle}>LLM</div>
              <div className={styles.cardBadge}>Baseline</div>
            </div>
            <div className={styles.responseBox}>
              <div className={styles.responseHeader}>
                <Activity size={14} />
                <span>AI Response</span>
              </div>
              <div className={styles.responseBody}>
                <span className={styles.typing}>Streaming response...</span>
              </div>
            </div>
            <label className={styles.queryLabel}></label>
            <div className={styles.queryRow}>
              <input
                className={styles.queryInput}
                placeholder="Type your query here"
              />
              <button className={styles.sendButton} type="button">
                <Send size={14} /> Send
              </button>
            </div>
          </div>
          <div className={styles.divider} />
          <div className={styles.cardBottom}>
            <div className={styles.metricsTitle}>TOKENS AND RESPONSE TIME</div>
            <div className={styles.metricsGrid}>
              <div className={styles.metricBox}>
                <span><Hash size={12} /> Prompt Tokens</span>
                <strong>--</strong>
                <div className={styles.metricBar} />
              </div>
              <div className={styles.metricBox}>
                <span><Cpu size={12} /> Completion</span>
                <strong>--</strong>
                <div className={styles.metricBar} />
              </div>
              <div className={styles.metricBox}>
                <span><Database size={12} /> Total</span>
                <strong>--</strong>
                <div className={styles.metricBar} />
              </div>
              <div className={styles.metricBox}>
                <span><Timer size={12} /> Response Time</span>
                <strong>--</strong>
                <div className={styles.metricBar} />
              </div>
            </div>
          </div>
        </motion.div>

        <motion.div
          className={`${styles.card} ${styles.rag}`}
          whileHover={{ y: -6 }}
          transition={{ duration: 0.3 }}
        >
          <div className={styles.cardTop}>
            <div className={styles.cardHeader}>
              <div className={styles.cardTitle}>BASIC RAG</div>
              <div className={styles.cardBadge}>Standard</div>
            </div>
            <div className={styles.responseBox}>
              <div className={styles.responseHeader}>
                <Activity size={14} />
                <span>AI Response</span>
              </div>
              <div className={styles.responseBody}>
                <span className={styles.typing}>Retrieving context...</span>
              </div>
            </div>
            <label className={styles.queryLabel}></label>
            <div className={styles.queryRow}>
              <input
                className={styles.queryInput}
                placeholder="Type your query here"
              />
              <button className={styles.sendButton} type="button">
                <Send size={14} /> Send
              </button>
            </div>
          </div>
          <div className={styles.divider} />
          <div className={styles.cardBottom}>
            <div className={styles.metricsTitle}>TOKENS AND RESPONSE TIME</div>
            <div className={styles.metricsGrid}>
              <div className={styles.metricBox}>
                <span><Hash size={12} /> Prompt Tokens</span>
                <strong>--</strong>
                <div className={styles.metricBar} />
              </div>
              <div className={styles.metricBox}>
                <span><Cpu size={12} /> Completion</span>
                <strong>--</strong>
                <div className={styles.metricBar} />
              </div>
              <div className={styles.metricBox}>
                <span><Database size={12} /> Total</span>
                <strong>--</strong>
                <div className={styles.metricBar} />
              </div>
              <div className={styles.metricBox}>
                <span><Timer size={12} /> Response Time</span>
                <strong>--</strong>
                <div className={styles.metricBar} />
              </div>
            </div>
          </div>
        </motion.div>

        <motion.div
          className={`${styles.card} ${styles.graph}`}
          whileHover={{ y: -6, scale: 1.01 }}
          transition={{ duration: 0.3 }}
        >
          <div className={styles.cardTop}>
            <div className={styles.cardHeader}>
              <div className={styles.cardTitle}>GRAPH RAG</div>
              <div className={styles.cardBadge}>Optimized</div>
            </div>
            <div className={styles.responseBox}>
              <div className={styles.responseHeader}>
                <Activity size={14} />
                <span>AI Response</span>
              </div>
              <div className={styles.responseBody}>
                <span className={styles.typing}>Synthesizing multi-hop reasoning...</span>
              </div>
              <div className={styles.graphMini}>
                <div className={styles.graphNode}></div>
                <div className={styles.graphEdge} />
                <div className={styles.graphNode}></div>
                <div className={styles.graphEdge} />
                <div className={styles.graphNode}></div>
              </div>
            </div>
            
            <label className={styles.queryLabel}></label>
            <div className={styles.queryRow}>
              <input
                className={styles.queryInput}
                placeholder="Type your query here"
              />
              <button className={styles.sendButton} type="button">
                <Send size={14} /> Send
              </button>
            </div>
          </div>
          <div className={styles.divider} />
          <div className={styles.cardBottom}>
            <div className={styles.metricsTitle}>TOKENS AND RESPONSE TIME</div>
            <div className={styles.metricsGrid}>
              <div className={styles.metricBox}>
                <span><Hash size={12} /> Prompt Tokens</span>
                <strong>--</strong>
                <div className={styles.metricBar} />
              </div>
              <div className={styles.metricBox}>
                <span><Cpu size={12} /> Completion</span>
                <strong>--</strong>
                <div className={styles.metricBar} />
              </div>
              <div className={styles.metricBox}>
                <span><Database size={12} /> Total</span>
                <strong>--</strong>
                <div className={styles.metricBar} />
              </div>
              <div className={styles.metricBox}>
                <span><Timer size={12} /> Response Time</span>
                <strong>--</strong>
                <div className={styles.metricBar} />
              </div>
            </div>
          </div>
        </motion.div>
      </div>

      <div className={styles.analyticsSection}>
        <div className={styles.analyticsHeader}>
          <div>
            <h2>Benchmark Analytics</h2>
            <p>Token efficiency, latency, and cost trends across pipelines.</p>
          </div>
          <div className={styles.analyticsPill}>
            <Network size={14} /> Live Benchmarks
          </div>
        </div>

        <div className={styles.analyticsGrid}>
          <motion.div className={styles.analyticsCard} whileHover={{ y: -4 }}>
            <div className={styles.analyticsTitle}>Token Usage Trend</div>
            <ResponsiveContainer width="100%" height={240}>
              <LineChart data={tokenTrend}>
                <CartesianGrid stroke="rgba(15, 23, 42, 0.08)" />
                <XAxis dataKey="name" stroke="rgba(15, 23, 42, 0.6)" />
                <YAxis stroke="rgba(15, 23, 42, 0.6)" />
                <Tooltip
                  contentStyle={{
                    background: 'rgba(255, 255, 255, 0.95)',
                    border: '1px solid rgba(15, 23, 42, 0.08)',
                    borderRadius: '8px',
                  }}
                />
                <Line type="monotone" dataKey="llm" stroke="#94a3b8" strokeWidth={2} />
                <Line type="monotone" dataKey="rag" stroke="#60a5fa" strokeWidth={2} />
                <Line type="monotone" dataKey="graph" stroke="#22c55e" strokeWidth={3} />
              </LineChart>
            </ResponsiveContainer>
          </motion.div>

          <motion.div className={styles.analyticsCard} whileHover={{ y: -4 }}>
            <div className={styles.analyticsTitle}>Latency Comparison</div>
            <ResponsiveContainer width="100%" height={240}>
              <BarChart data={latencyData}>
                <CartesianGrid stroke="rgba(15, 23, 42, 0.08)" />
                <XAxis dataKey="name" stroke="rgba(15, 23, 42, 0.6)" />
                <YAxis stroke="rgba(15, 23, 42, 0.6)" />
                <Tooltip
                  contentStyle={{
                    background: 'rgba(255, 255, 255, 0.95)',
                    border: '1px solid rgba(15, 23, 42, 0.08)',
                    borderRadius: '8px',
                  }}
                />
                <Bar dataKey="value" fill="url(#latencyGradient)" radius={[6, 6, 0, 0]} />
                <defs>
                  <linearGradient id="latencyGradient" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="0%" stopColor="#60a5fa" />
                    <stop offset="100%" stopColor="#2563eb" />
                  </linearGradient>
                </defs>
              </BarChart>
            </ResponsiveContainer>
          </motion.div>

          <motion.div className={styles.analyticsCard} whileHover={{ y: -4 }}>
            <div className={styles.analyticsTitle}>Cost Reduction</div>
            <ResponsiveContainer width="100%" height={240}>
              <AreaChart data={costData}>
                <CartesianGrid stroke="rgba(15, 23, 42, 0.08)" />
                <XAxis dataKey="name" stroke="rgba(15, 23, 42, 0.6)" />
                <YAxis stroke="rgba(15, 23, 42, 0.6)" />
                <Tooltip
                  contentStyle={{
                    background: 'rgba(255, 255, 255, 0.95)',
                    border: '1px solid rgba(15, 23, 42, 0.08)',
                    borderRadius: '8px',
                  }}
                />
                <Area type="monotone" dataKey="value" stroke="#22c55e" fill="rgba(34, 197, 94, 0.2)" />
              </AreaChart>
            </ResponsiveContainer>
          </motion.div>
        </div>
      </div>
    </div>
  );
};

export default Dashboard;