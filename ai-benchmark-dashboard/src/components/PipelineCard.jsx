import { motion } from 'framer-motion';
import { MessageSquare, BarChart3, Zap, Clock, DollarSign, Target, Award, GitBranch } from 'lucide-react';
import MetricCard from './MetricCard';
import styles from './PipelineCard.module.css';

const PipelineCard = ({ title, icon: Icon, badge, badgeColor, isBest, data, isLoading }) => {
  const metrics = data ? [
    { label: 'Prompt Tokens', value: data.metrics.tokens, icon: MessageSquare },
    { label: 'Response Time', value: `${data.metrics.time}s`, icon: Clock },
    { label: 'Cost', value: `$${data.metrics.cost}`, icon: DollarSign },
    { label: 'Accuracy', value: `${(data.metrics.accuracy * 100).toFixed(1)}%`, icon: Target },
  ] : [];

  return (
    <motion.div 
      className={`${styles.card} ${isBest ? styles.bestPerformer : ''}`}
      whileHover={{ y: -8 }}
      transition={{ duration: 0.3 }}
    >
      <div className={styles.header}>
        <div className={styles.iconWrapper}>
          <Icon size={24} className={styles.icon} />
        </div>
        <div className={styles.titleSection}>
          <h3 className={styles.title}>{title}</h3>
          <span className={styles.badge} style={{ backgroundColor: badgeColor }}>
            {badge}
          </span>
        </div>
        {isBest && (
          <motion.div 
            className={styles.bestBadge}
            animate={{ scale: [1, 1.1, 1] }}
            transition={{ duration: 2, repeat: Infinity }}
          >
            <Award size={16} />
            Best Performer
          </motion.div>
        )}
      </div>

      <div className={styles.content}>
        <div className={styles.querySection}>
          <div className={styles.queryBubble}>
            <MessageSquare size={16} />
            <span>User query will appear here...</span>
          </div>
          
          <div className={styles.responseContainer}>
            {isLoading ? (
              <div className={styles.loading}>
                <motion.div 
                  className={styles.typingIndicator}
                  animate={{ opacity: [0.5, 1, 0.5] }}
                  transition={{ duration: 1.5, repeat: Infinity }}
                >
                  Generating response...
                </motion.div>
              </div>
            ) : data ? (
              <div className={styles.response}>
                {data.response}
              </div>
            ) : (
              <div className={styles.placeholder}>
                Response will appear here after query submission
              </div>
            )}
          </div>
        </div>

        <div className={styles.metricsGrid}>
          {metrics.map((metric, index) => (
            <motion.div
              key={metric.label}
              initial={{ opacity: 0, scale: 0.8 }}
              animate={{ opacity: 1, scale: 1 }}
              transition={{ duration: 0.4, delay: 0.1 * index }}
            >
              <MetricCard {...metric} />
            </motion.div>
          ))}
        </div>

        {isBest && (
          <div className={styles.graphVisualization}>
            <h4>Multi-Hop Reasoning Path</h4>
            <div className={styles.miniGraph}>
              <motion.div 
                className={styles.node}
                animate={{ scale: [1, 1.2, 1] }}
                transition={{ duration: 2, repeat: Infinity }}
              >
                Entity A
              </motion.div>
              <motion.div 
                className={styles.arrow}
                animate={{ x: [0, 10, 0] }}
                transition={{ duration: 1.5, repeat: Infinity }}
              >
                →
              </motion.div>
              <motion.div 
                className={styles.node}
                animate={{ scale: [1, 1.2, 1] }}
                transition={{ duration: 2, repeat: Infinity, delay: 0.5 }}
              >
                Relation
              </motion.div>
              <motion.div 
                className={styles.arrow}
                animate={{ x: [0, 10, 0] }}
                transition={{ duration: 1.5, repeat: Infinity, delay: 0.5 }}
              >
                →
              </motion.div>
              <motion.div 
                className={styles.node}
                animate={{ scale: [1, 1.2, 1] }}
                transition={{ duration: 2, repeat: Infinity, delay: 1 }}
              >
                Entity B
              </motion.div>
            </div>
          </div>
        )}
      </div>
    </motion.div>
  );
};

export default PipelineCard;