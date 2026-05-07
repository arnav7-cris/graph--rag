import { motion } from 'framer-motion';
import styles from './MetricCard.module.css';

const MetricCard = ({ label, value, icon: Icon }) => {
  return (
    <motion.div 
      className={styles.card}
      whileHover={{ scale: 1.05 }}
      transition={{ duration: 0.2 }}
    >
      <div className={styles.iconWrapper}>
        <Icon size={16} className={styles.icon} />
      </div>
      <div className={styles.content}>
        <div className={styles.value}>{value}</div>
        <div className={styles.label}>{label}</div>
      </div>
    </motion.div>
  );
};

export default MetricCard;