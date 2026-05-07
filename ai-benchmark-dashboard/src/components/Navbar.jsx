import { Link, useLocation } from 'react-router-dom';
import { motion } from 'framer-motion';
import { Github, Activity } from 'lucide-react';
import styles from './Navbar.module.css';

const Navbar = () => {
  const location = useLocation();

  return (
    <motion.nav 
      className={styles.navbar}
      initial={{ y: -100 }}
      animate={{ y: 0 }}
      transition={{ duration: 0.5 }}
    >
      <div className={styles.container}>
        <Link to="/" className={styles.logo}>
          <motion.span 
            className={styles.logoText}
            whileHover={{ scale: 1.05 }}
          >
            GraphRAG Benchmark
          </motion.span>
        </Link>

        <div className={styles.navLinks}>
          <Link 
            to="/" 
            className={`${styles.navLink} ${location.pathname === '/' ? styles.active : ''}`}
          >
            Dashboard
          </Link>
          <Link 
            to="/analytics" 
            className={`${styles.navLink} ${location.pathname === '/analytics' ? styles.active : ''}`}
          >
            Analytics
          </Link>
          <Link 
            to="/reports" 
            className={styles.navLink}
          >
            Reports
          </Link>
        </div>

        <div className={styles.rightSection}>
          <motion.a 
            href="https://github.com" 
            target="_blank" 
            rel="noopener noreferrer"
            className={styles.githubBtn}
            whileHover={{ scale: 1.1 }}
            whileTap={{ scale: 0.95 }}
          >
            <Github size={20} />
          </motion.a>
          
          <div className={styles.status}>
            <Activity size={16} className={styles.statusIcon} />
            <span className={styles.statusText}>Online</span>
            <motion.div 
              className={styles.statusDot}
              animate={{ opacity: [1, 0.5, 1] }}
              transition={{ duration: 2, repeat: Infinity }}
            />
          </div>
        </div>
      </div>
    </motion.nav>
  );
};

export default Navbar;