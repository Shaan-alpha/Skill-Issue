"use client";

import { LazyMotion, MotionConfig, domAnimation } from "framer-motion";

// reducedMotion="user": with the system's reduce-motion setting on, Framer
// skips transform and layout animations (the staggered cards, the tier
// ladder's widths, the mode toggle) and keeps plain fades. Other properties
// still animate: the score ring's strokeDashoffset sweep checks
// useReducedMotionConfig() itself (results-view.tsx).
export function FramerProvider({ children }: { children: React.ReactNode }) {
  return (
    <LazyMotion features={domAnimation} strict>
      <MotionConfig reducedMotion="user">{children}</MotionConfig>
    </LazyMotion>
  );
}
