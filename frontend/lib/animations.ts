/**
 * Apple Design System - Animation Utilities
 *
 * Provides reusable animation configurations for Framer Motion
 * following Apple's design principles: smooth, natural, and purposeful.
 */

// ============================================
// EASING FUNCTIONS
// ============================================

/**
 * Apple's signature easing curve
 * Creates smooth, natural motion with slight overshoot
 */
export const appleEasing = [0.16, 1, 0.3, 1] as const;

/**
 * Quick easing for micro-interactions
 */
export const quickEasing = [0.4, 0, 0.2, 1] as const;

/**
 * Smooth easing for page transitions
 */
export const smoothEasing = [0.25, 0.1, 0.25, 1] as const;

// ============================================
// TRANSITION PRESETS
// ============================================

export const appleTransitions = {
  /**
   * Spring physics - Natural, bouncy motion
   * Best for: Interactive elements, modals, drawers
   */
  spring: {
    type: 'spring' as const,
    stiffness: 300,
    damping: 30,
  },

  /**
   * Smooth transition - Apple's signature motion
   * Best for: Page transitions, content reveals
   */
  smooth: {
    duration: 0.4,
    ease: appleEasing,
  },

  /**
   * Quick transition - Fast micro-interactions
   * Best for: Hover effects, button presses
   */
  quick: {
    duration: 0.2,
    ease: quickEasing,
  },

  /**
   * Slow transition - Dramatic reveals
   * Best for: Hero sections, important content
   */
  slow: {
    duration: 0.6,
    ease: smoothEasing,
  },
} as const;

// ============================================
// ANIMATION VARIANTS
// ============================================

/**
 * Fade in animation
 * Usage: <motion.div variants={fadeIn} initial="initial" animate="animate" />
 */
export const fadeIn = {
  initial: { opacity: 0 },
  animate: { opacity: 1 },
  exit: { opacity: 0 },
};

/**
 * Slide up animation
 * Usage: <motion.div variants={slideUp} initial="initial" animate="animate" />
 */
export const slideUp = {
  initial: { opacity: 0, y: 20 },
  animate: { opacity: 1, y: 0 },
  exit: { opacity: 0, y: -20 },
};

/**
 * Slide down animation
 */
export const slideDown = {
  initial: { opacity: 0, y: -20 },
  animate: { opacity: 1, y: 0 },
  exit: { opacity: 0, y: 20 },
};

/**
 * Slide from right (for sidebars, drawers)
 */
export const slideFromRight = {
  initial: { x: '100%' },
  animate: { x: 0 },
  exit: { x: '100%' },
};

/**
 * Slide from left
 */
export const slideFromLeft = {
  initial: { x: '-100%' },
  animate: { x: 0 },
  exit: { x: '-100%' },
};

/**
 * Slide from bottom (for modals, sheets)
 */
export const slideFromBottom = {
  initial: { y: '100%' },
  animate: { y: 0 },
  exit: { y: '100%' },
};

/**
 * Scale in animation (for modals, popovers)
 */
export const scaleIn = {
  initial: { opacity: 0, scale: 0.95 },
  animate: { opacity: 1, scale: 1 },
  exit: { opacity: 0, scale: 0.95 },
};

/**
 * Scale and fade (for cards, buttons)
 */
export const scaleAndFade = {
  initial: { opacity: 0, scale: 0.9 },
  animate: { opacity: 1, scale: 1 },
  exit: { opacity: 0, scale: 0.9 },
};

// ============================================
// HOVER ANIMATIONS
// ============================================

/**
 * Lift effect on hover (for cards)
 */
export const hoverLift = {
  rest: { y: 0, scale: 1 },
  hover: { y: -4, scale: 1.02 },
};

/**
 * Scale up on hover (for buttons)
 */
export const hoverScale = {
  rest: { scale: 1 },
  hover: { scale: 1.05 },
  tap: { scale: 0.95 },
};

/**
 * Glow effect on hover
 */
export const hoverGlow = {
  rest: { boxShadow: '0 4px 6px rgba(0, 0, 0, 0.07)' },
  hover: { boxShadow: '0 10px 40px rgba(0, 0, 0, 0.12)' },
};

// ============================================
// STAGGER ANIMATIONS
// ============================================

/**
 * Stagger children animation
 * Usage: <motion.div variants={staggerContainer}>
 *          <motion.div variants={staggerItem} />
 *        </motion.div>
 */
export const staggerContainer = {
  animate: {
    transition: {
      staggerChildren: 0.1,
    },
  },
};

export const staggerItem = {
  initial: { opacity: 0, y: 20 },
  animate: { opacity: 1, y: 0 },
};

// ============================================
// PAGE TRANSITIONS
// ============================================

/**
 * Page transition variants
 * Usage: <motion.div variants={pageTransition} initial="initial" animate="animate" exit="exit" />
 */
export const pageTransition = {
  initial: { opacity: 0, y: 20 },
  animate: { opacity: 1, y: 0 },
  exit: { opacity: 0, y: -20 },
};

/**
 * Modal backdrop animation
 */
export const backdropAnimation = {
  initial: { opacity: 0 },
  animate: { opacity: 1 },
  exit: { opacity: 0 },
};

// ============================================
// UTILITY FUNCTIONS
// ============================================

/**
 * Create a custom delay for stagger effects
 */
export const createStagger = (delayPerItem: number = 0.1) => ({
  animate: {
    transition: {
      staggerChildren: delayPerItem,
    },
  },
});

/**
 * Create a custom spring animation
 */
export const createSpring = (stiffness: number = 300, damping: number = 30) => ({
  type: 'spring' as const,
  stiffness,
  damping,
});

/**
 * Create a custom duration-based animation
 */
export const createTween = (duration: number = 0.4, ease = appleEasing) => ({
  duration,
  ease,
});

// ============================================
// GESTURE ANIMATIONS
// ============================================

/**
 * Drag constraints for draggable elements
 */
export const dragConstraints = {
  top: 0,
  left: 0,
  right: 0,
  bottom: 0,
};

/**
 * Swipe gesture configuration
 */
export const swipeConfig = {
  threshold: 50, // Minimum distance to trigger swipe
  velocity: 500, // Minimum velocity to trigger swipe
};

// ============================================
// LOADING ANIMATIONS
// ============================================

/**
 * Pulse animation for loading states
 */
export const pulse = {
  animate: {
    scale: [1, 1.05, 1],
    opacity: [1, 0.8, 1],
    transition: {
      duration: 1.5,
      repeat: Infinity,
      ease: 'easeInOut',
    },
  },
};

/**
 * Spin animation for loading spinners
 */
export const spin = {
  animate: {
    rotate: 360,
    transition: {
      duration: 1,
      repeat: Infinity,
      ease: 'linear',
    },
  },
};

/**
 * Skeleton loading animation
 */
export const skeletonPulse = {
  animate: {
    opacity: [0.5, 1, 0.5],
    transition: {
      duration: 1.5,
      repeat: Infinity,
      ease: 'easeInOut',
    },
  },
};
