import React from 'react';
import { AbsoluteFill, Img, interpolate, spring, staticFile, useCurrentFrame, useVideoConfig } from 'remotion';

export const OutroCard: React.FC<{ ctaKeyword?: string; hasFounderPhoto?: boolean }> = ({
  ctaKeyword = 'DEMO',
  hasFounderPhoto = true,
}) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const pop = spring({ frame, fps, config: { damping: 14, stiffness: 130 } });
  const opacity = interpolate(frame, [0, 8], [0, 1], { extrapolateRight: 'clamp' });

  return (
    <AbsoluteFill
      style={{
        opacity,
        background:
          'radial-gradient(circle at 50% 25%, rgba(56,189,248,0.28), transparent 55%), #050814',
        justifyContent: 'center',
        alignItems: 'center',
        padding: '80px 64px',
        zIndex: 50,
      }}
    >
      <div
        style={{
          transform: `scale(${interpolate(pop, [0, 1], [0.88, 1])})`,
          width: '100%',
          background: 'rgba(15, 23, 42, 0.92)',
          border: '2px solid rgba(56, 189, 248, 0.45)',
          borderRadius: 42,
          padding: '64px 48px',
          display: 'flex',
          flexDirection: 'column',
          alignItems: 'center',
          textAlign: 'center',
          gap: 28,
          boxShadow: '0 32px 90px rgba(0,0,0,0.7)',
        }}
      >
        {hasFounderPhoto ? (
          <Img
            src={staticFile('media/founder.jpg')}
            style={{
              width: 210,
              height: 210,
              borderRadius: '50%',
              objectFit: 'cover',
              border: '5px solid #38bdf8',
              boxShadow: '0 0 40px rgba(56,189,248,0.45)',
            }}
          />
        ) : null}

        <div
          style={{
            fontSize: 30,
            fontWeight: 800,
            color: '#38bdf8',
            letterSpacing: 1,
          }}
        >
          @techhanu.io
        </div>

        <div
          style={{
            fontSize: 64,
            fontWeight: 900,
            lineHeight: 1.08,
            color: '#ffffff',
          }}
        >
          Comment or DM{' '}
          <span
            style={{
              background: '#facc15',
              color: '#020617',
              padding: '4px 20px',
              borderRadius: 16,
            }}
          >
            "{ctaKeyword}"
          </span>
        </div>

        <div style={{ fontSize: 34, color: '#cbd5e1', lineHeight: 1.35, fontWeight: 500 }}>
          AI Agents • WhatsApp Automation • Smart POS for Local Indian Businesses
        </div>

        <div
          style={{
            marginTop: 8,
            background: 'linear-gradient(90deg, #22c55e, #38bdf8)',
            color: '#020617',
            fontSize: 28,
            fontWeight: 900,
            padding: '18px 42px',
            borderRadius: 999,
          }}
        >
          FOLLOW FOR DAILY AUTOMATION DROPS →
        </div>
      </div>
    </AbsoluteFill>
  );
};
