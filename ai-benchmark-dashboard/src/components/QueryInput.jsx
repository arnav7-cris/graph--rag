import { useState } from 'react';
import { motion } from 'framer-motion';
import { Send, Zap, Database, Network, Cpu, BarChart3 } from 'lucide-react';
import styles from './QueryInput.module.css';

const QueryInput = ({ onSubmit, isLoading }) => {
  const [query, setQuery] = useState('');

  const handleSubmit = (e) => {
    e.preventDefault();
    if (query.trim() && !isLoading) {
      onSubmit(query);
    }
  };

  const tags = [
    { icon: Network, text: 'Multi-hop Reasoning' },
    { icon: Zap, text: 'Token Optimization' },
    { icon: Database, text: 'Knowledge Graphs' },
    { icon: Cpu, text: 'Vector Retrieval' },
    { icon: BarChart3, text: 'AI Benchmarking' },
  ];

  return (
    <section className={styles.section}>
      <div className={styles.container}>
        <motion.form 
          className={styles.form}
          onSubmit={handleSubmit}
          initial={{ opacity: 0, y: 30 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.6 }}
        >
          <div className={styles.inputGroup}>
            <input
              type="text"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="Ask a complex multi-hop reasoning question..."
              className={styles.input}
              disabled={isLoading}
            />
            <motion.button
              type="submit"
              className={styles.submitBtn}
              disabled={!query.trim() || isLoading}
              whileHover={{ scale: 1.05 }}
              whileTap={{ scale: 0.95 }}
            >
              <Send size={20} />
            </motion.button>
          </div>
        </motion.form>

        <motion.div 
          className={styles.tags}
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.6, delay: 0.2 }}
        >
          {tags.map((tag, index) => (
            <motion.div
              key={tag.text}
              className={styles.tag}
              initial={{ opacity: 0, scale: 0.8 }}
              animate={{ opacity: 1, scale: 1 }}
              transition={{ duration: 0.4, delay: 0.1 * index }}
              whileHover={{ scale: 1.05 }}
            >
              <tag.icon size={16} />
              <span>{tag.text}</span>
            </motion.div>
          ))}
        </motion.div>
      </div>
    </section>
  );
};

export default QueryInput;