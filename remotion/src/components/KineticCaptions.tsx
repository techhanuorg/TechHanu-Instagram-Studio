import React from 'react';
import { spring, useCurrentFrame, useVideoConfig } from 'remotion';

export interface TimedWord {
  word: string;
  start: number;
  end: number;
  highlight?: boolean;
}

export const KineticCaptions: React.FC<{ words: TimedWord[] }> = ({ words }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const t = frame / fps;

  if (!words || words.length === 0) return null;

  const chunkSize = 3;
  let activeIndex = words.findIndex((w) => t >= w.start && t <= w.end);
  if (activeIndex === -1) {
    // Hold last spoken word briefly until next starts
    for (let i = words.length - 1; i >= 0; i -= 1) {
      if (t >= words[i].start) {
        activeIndex = i;
        break;
      }
    }
  }
  if (activeIndex === -1) return null;

  const chunkStart = Math.floor(activeIndex / chunkSize) * chunkSize;
  const chunk = words.slice(chunkStart, chunkStart + chunkSize);

  return (
    <div
      style={{
        position: 'absolute',
        left: 52,
        right: 52,
        bottom: 290,
        display: 'flex',
        flexWrap: 'wrap',
        justifyContent: 'center',
        alignItems: 'center',
        gap: '12px 16px',
        zIndex: 30,
        pointerEvents: 'none',
      }}
    >
      {chunk.map((item, idx) => {
        const globalIdx = chunkStart + idx;
        const isActive = globalIdx === activeIndex;
        const wordStartFrame = Math.floor(item.start * fps);
        const pop = isActive
          ? spring({
              frame: Math.max(0, frame - wordStartFrame),
              fps,
              config: { damping: 12, stiffness: 220 },
            })
          : 0;
        const scale = isActive ? 1 + 0.14 * pop : 1;

        let color = '#ffffff';
        let bg = 'rgba(2, 6, 23, 0.72)';
        if (isActive && item.highlight) {
          color = '#020617';
          bg = '#facc15';
        } else if (isActive) {
          color = '#020617';
          bg = '#38bdf8';
        } else if (item.highlight) {
          color = '#facc15';
        }

        return (
          <span
            key={`${item.word}-${globalIdx}`}
            style={{
              display: 'inline-block',
              transform: `scale(${scale})`,
              backgroundColor: bg,
              color,
              fontSize: 54,
              fontWeight: 900,
              lineHeight: 1.15,
              padding: '8px 18px',
              borderRadius: 16,
              textTransform: 'uppercase',
              letterSpacing: -0.5,
              textShadow: isActive ? 'none' : '0 4px 18px rgba(0,0,0,0.95)',
              boxShadow: isActive
                ? '0 12px 32px rgba(0,0,0,0.55)'
                : '0 6px 20px rgba(0,0,0,0.4)',
            }}
          >
            {item.word}
          </span>
        );
      })}
    </div>
  );
};
