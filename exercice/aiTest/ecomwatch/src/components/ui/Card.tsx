import type { HTMLMotionProps } from 'framer-motion';
import { motion } from 'framer-motion';

interface CardProps extends HTMLMotionProps<"div"> {
  hover?: boolean;
}

export const Card = ({ 
  children, 
  className = '',
  hover = true,
  ...props 
}: CardProps) => {
  return (
    <motion.div
      className={`
        glass p-6 rounded-xl
        border border-gray-200/20
        backdrop-blur-lg
        ${hover ? 'hover:-translate-y-2 hover:shadow-glow' : ''}
        transition-all duration-300
        ${className}
      `}
      whileHover={hover ? { scale: 1.02 } : undefined}
      transition={{ 
        duration: 0.3,
        ease: [0.23, 1, 0.32, 1]
      }}
      {...props}
    >
      {children}
    </motion.div>
  );
};