"use client";

import { LazyMotion, MotionConfig, domAnimation } from "framer-motion";

// reducedMotion="user": with the system's reduce-motion setting on, Framer
// skips transform and layout animations (the score ring, the staggered cards,
// the tier ladder) and keeps plain fades.
export function FramerProvider({ children }: { children: React.ReactNode }) {
  return (
    <LazyMotion features={domAnimation} strict>
      <MotionConfig reducedMotion="user">{children}</MotionConfig>
    </LazyMotion>
  );
}
