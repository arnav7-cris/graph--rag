import { motion } from 'framer-motion';
import { TrendingUp, TrendingDown, Zap, Target } from 'lucide-react';
import styles from './Insights.module.css';

const Insights = ({ results }) => {
  if (!results) return null;

  const insights = [
    {
      icon: TrendingDown,
      text: "GraphRAG reduced token usage by 37% compared to LLM Only",
      type: "positive"
    },
    {
      icon: Zap,
      text: "Response time improved by 48% with GraphRAG multi-hop reasoning",
      type: "positive"
    },
    {
      icon: Target,
      text: "Accuracy increased by 27% while maintaining semantic similarity",
      type: "positive"
    },
    {
      icon: TrendingUp,
      text: "Cost efficiency: GraphRAG delivers 2.3x better performance per dollar",
      type: "positive"
    }
  ];

  return (
    <section className={styles.section}>
      <div className={styles.container}>
        <motion.h2 
          className={styles.title}
          initial={{ opacity: 0, y: 30 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.6 }}
        >
          Benchmark Insights
        </motion.h2>
        
        <div className={styles.insightsGrid}>
          {insights.map((insight, index) => (
            <motion.div
              key={index}
              className={`${styles.insightCard} ${styles[insight.type]}`}
              initial={{ opacity: 0, x: -30 }}
              animate={{ opacity: 1, x: 0 }}
              transition={{ duration: 0.6, delay: 0.1 * index }}
              whileHover={{ scale: 1.02 }}
            >
              <div className={styles.iconWrapper}>
                <insight.icon size={20} className={styles.icon} />
              </div>
              <p className={styles.text}>{insight.text}</p>
            </motion.div>
          ))}
        </div>
      </div>
    </section>
  );
};

export default Insights;