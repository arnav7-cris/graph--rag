import { motion } from 'framer-motion';
import { Cpu, Database, Network, TrendingUp, Clock, DollarSign, Target, Award } from 'lucide-react';
import PipelineCard from './PipelineCard';
import styles from './PipelineComparison.module.css';

const PipelineComparison = ({ results, isLoading }) => {
  const pipelines = [
    {
      id: 'llm',
      title: 'LLM Only',
      icon: Cpu,
      badge: 'Baseline',
      badgeColor: '#666',
      data: results?.llm
    },
    {
      id: 'basicRag',
      title: 'Basic RAG',
      icon: Database,
      badge: 'Standard',
      badgeColor: '#ffa500',
      data: results?.basicRag
    },
    {
      id: 'graphRag',
      title: 'GraphRAG',
      icon: Network,
      badge: 'Optimized',
      badgeColor: '#00ff00',
      isBest: true,
      data: results?.graphRag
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
          Pipeline Comparison
        </motion.h2>
        
        <div className={styles.grid}>
          {pipelines.map((pipeline, index) => (
            <motion.div
              key={pipeline.id}
              initial={{ opacity: 0, y: 30 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.6, delay: 0.1 * index }}
            >
              <PipelineCard 
                {...pipeline}
                isLoading={isLoading}
              />
            </motion.div>
          ))}
        </div>
      </div>
    </section>
  );
};

export default PipelineComparison;