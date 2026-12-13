import { motion, useInView, useReducedMotion } from "framer-motion";
import { useRef } from "react";

export function IsometricScene({ calmed = false }: { calmed?: boolean }) {
  const ref = useRef<HTMLDivElement>(null);
  const isInView = useInView(ref, { amount: 0.1 });
  const reduceMotion = useReducedMotion();
  const active = isInView && !reduceMotion;

  return (
    <div ref={ref} aria-hidden="true" className={`w-full select-none ${calmed ? "opacity-55" : "opacity-100"}`}>
      <svg
        viewBox="0 0 1100 420"
        className="mx-auto h-auto max-h-[420px] w-full max-w-[1100px]"
        fill="none"
      >
        <defs>
          <filter id="glow" x="-20%" y="-20%" width="140%" height="140%">
            <feGaussianBlur stdDeviation="6" result="blur" />
            <feMerge>
              <feMergeNode in="blur" />
              <feMergeNode in="SourceGraphic" />
            </feMerge>
          </filter>
          <linearGradient id="cableLeft" x1="250" y1="310" x2="500" y2="310" gradientUnits="userSpaceOnUse">
            <stop offset="0%" stopColor="#7B5CFF" />
            <stop offset="100%" stopColor="#FFA62B" />
          </linearGradient>
          <linearGradient id="cableRight" x1="600" y1="310" x2="850" y2="310" gradientUnits="userSpaceOnUse">
            <stop offset="0%" stopColor="#FFA62B" />
            <stop offset="100%" stopColor="#E56BB5" />
          </linearGradient>
        </defs>

        {/* Faint ambient particles */}
        {[
          [180, 90], [340, 60], [550, 45], [760, 75], [920, 100], [420, 210], [700, 200],
        ].map(([cx, cy], idx) => (
          <motion.circle
            key={idx}
            cx={cx}
            cy={cy}
            r="2"
            fill="#E56BB5"
            opacity="0.45"
            animate={active ? { opacity: [0.2, 0.7, 0.2], y: [0, -6, 0] } : undefined}
            transition={{ duration: 8, delay: idx * 0.6, repeat: Infinity }}
          />
        ))}

        {/* Curved glowing cables */}
        <path d="M 245 290 C 330 350, 410 350, 495 305" stroke="url(#cableLeft)" strokeWidth="4" filter="url(#glow)" />
        <path d="M 605 305 C 690 350, 770 350, 855 290" stroke="url(#cableRight)" strokeWidth="4" filter="url(#glow)" />

        {/* Light pulses along cables */}
        <motion.circle
          r="5"
          fill="#FFE45C"
          filter="url(#glow)"
          animate={active ? { cx: [250, 370, 495], cy: [290, 342, 305], opacity: [0, 1, 0] } : undefined}
          transition={{ duration: 4, repeat: Infinity, ease: "easeInOut" }}
        />
        <motion.circle
          r="5"
          fill="#FFA62B"
          filter="url(#glow)"
          animate={active ? { cx: [605, 730, 855], cy: [305, 342, 290], opacity: [0, 1, 0] } : undefined}
          transition={{ duration: 4, delay: 2, repeat: Infinity, ease: "easeInOut" }}
        />

        {/* LEFT: Isometric stacked documents + scanner arm */}
        <g transform="translate(80, 150)">
          <polygon points="80,110 170,60 260,110 170,160" fill="#4C35A6" stroke="#7B5CFF" strokeWidth="1" />
          <polygon points="80,110 170,160 170,178 80,128" fill="#2A196E" />
          <polygon points="170,160 260,110 260,128 170,178" fill="#3B258E" />
          <polygon points="80,82 170,32 260,82 170,132" fill="#6347D1" stroke="#E56BB5" strokeWidth="1.2" />
          <polygon points="80,82 170,132 170,148 80,98" fill="#311D7A" />
          <polygon points="170,132 260,82 260,98 170,148" fill="#492EAB" />
          <motion.g
            animate={active ? { y: [0, -8, 0] } : undefined}
            transition={{ duration: 8, repeat: Infinity, ease: "easeInOut" }}
          >
            <polygon points="150,18 220,58 205,66 135,26" fill="#FFA62B" />
            <line x1="175" y1="44" x2="175" y2="85" stroke="#FFE45C" strokeWidth="2" strokeDasharray="3 3" />
          </motion.g>
        </g>

        {/* CENTRE: Glowing Re-ranker Platform (5 rising blocks) */}
        <g transform="translate(470, 215)">
          <polygon points="80,55 150,95 80,135 10,95" fill="#2E1A78" stroke="#7B5CFF" strokeWidth="1.5" />
          <polygon points="10,95 80,135 80,152 10,112" fill="#1D0F54" />
          <polygon points="80,135 150,95 150,112 80,152" fill="#261566" />
          <polygon points="80,68 128,95 80,122 32,95" fill="#FFA62B" opacity="0.28" filter="url(#glow)" />
          {[0, 1, 2, 3, 4].map((i) => {
            const dx = (i - 2) * 18;
            return (
              <motion.g
                key={i}
                animate={active ? { y: [0, -14 - i * 2, 0] } : undefined}
                transition={{ duration: 8, delay: i * 0.25, repeat: Infinity, ease: "easeInOut" }}
              >
                <polygon
                  points={`${80 + dx},68 ${92 + dx},75 ${80 + dx},82 ${68 + dx},75`}
                  fill="#FFE45C"
                />
                <polygon
                  points={`${68 + dx},75 ${80 + dx},82 ${80 + dx},96 ${68 + dx},89`}
                  fill="#E56BB5"
                />
                <polygon
                  points={`${80 + dx},82 ${92 + dx},75 ${92 + dx},89 ${80 + dx},96`}
                  fill="#7B5CFF"
                />
              </motion.g>
            );
          })}
        </g>

        {/* RIGHT: Isometric skyline of answer cards & citation towers */}
        <g transform="translate(790, 95)">
          <polygon points="100,40 155,70 100,100 45,70" fill="#7B5CFF" stroke="#E56BB5" strokeWidth="1" />
          <polygon points="45,70 100,100 100,220 45,190" fill="#2D1B73" />
          <polygon points="100,100 155,70 155,190 100,220" fill="#492EAB" />
          <polygon points="165,95 215,123 165,151 115,123" fill="#FFA62B" />
          <polygon points="115,123 165,151 165,235 115,207" fill="#3B258E" />
          <polygon points="165,151 215,123 215,207 165,235" fill="#5A3CC4" />
          <polygon points="55,145 95,167 55,189 15,167" fill="#E56BB5" />
          <polygon points="15,167 55,189 55,238 15,216" fill="#251664" />
          <polygon points="55,189 95,167 95,216 55,238" fill="#3B258E" />
        </g>
      </svg>
    </div>
  );
}
