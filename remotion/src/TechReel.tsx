import React from 'react';
import {
  AbsoluteFill,
  Audio,
  Sequence,
  interpolate,
  spring,
  useCurrentFrame,
  useVideoConfig,
} from 'remotion';

export interface ReelScene {
  label: string;
  headline: string;
  subtext: string;
  code?: string;
  duration_sec: number;
}

export interface TechReelProps {
  topic: string;
  repo_name: string;
  hook: string;
  scenes: ReelScene[];
  audioSrc?: string;
}

const SceneSlide: React.FC<{ scene: ReelScene; repoName: string; hook: string }> = ({
  scene,
  repoName,
  hook,
}) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();

  const scale = spring({ frame, fps, config: { damping: 14, stiffness: 110 } });
  const opacity = interpolate(frame, [0, 12], [0, 1], { extrapolateRight: 'clamp' });

  return (
    <AbsoluteFill
      style={{
        background: 'radial-gradient(circle at 20% 20%, #0f172a 0%, #020617 75%)',
        color: '#f8fafc',
        padding: '90px 64px 120px',
        justifyContent: 'space-between',
        fontFamily: 'Inter, system-ui, sans-serif',
      }}
    >
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
        <div
          style={{
            padding: '16px 28px',
            borderRadius: 999,
            border: '1px solid rgba(148,163,184,0.3)',
            backgroundColor: 'rgba(15,23,42,0.85)',
            fontSize: 30,
            fontWeight: 700,
          }}
        >
          @techhanu.io
        </div>
        <div
          style={{
            padding: '14px 26px',
            borderRadius: 999,
            border: '1px solid #38bdf8',
            color: '#38bdf8',
            fontSize: 26,
            fontWeight: 700,
          }}
        >
          {scene.label}
        </div>
      </div>

      <div
        style={{
          opacity,
          transform: `scale(${interpolate(scale, [0, 1], [0.94, 1])})`,
          backgroundColor: 'rgba(15,23,42,0.88)',
          border: '2px solid rgba(148,163,184,0.25)',
          borderRadius: 36,
          padding: '64px 52px',
        }}
      >
        <div style={{ color: '#38bdf8', fontSize: 28, fontWeight: 700, marginBottom: 20 }}>
          {repoName}
        </div>
        <div style={{ fontSize: 72, fontWeight: 800, lineHeight: 1.08, marginBottom: 24 }}>
          {scene.headline}
        </div>
        <div style={{ fontSize: 36, color: '#cbd5e1', lineHeight: 1.4 }}>{scene.subtext}</div>
        {scene.code ? (
          <pre
            style={{
              marginTop: 36,
              padding: 28,
              borderRadius: 20,
              backgroundColor: '#020617',
              color: '#38bdf8',
              fontSize: 30,
              fontFamily: 'monospace',
              whiteSpace: 'pre-wrap',
            }}
          >
            $ {scene.code}
          </pre>
        ) : null}
      </div>

      <div
        style={{
          borderLeft: '8px solid #38bdf8',
          backgroundColor: 'rgba(15,23,42,0.9)',
          padding: '26px 32px',
          borderRadius: 18,
          fontSize: 32,
          fontWeight: 600,
        }}
      >
        {hook}
      </div>
    </AbsoluteFill>
  );
};

export const TechReel: React.FC<TechReelProps> = ({ repo_name, hook, scenes, audioSrc }) => {
  const { fps } = useVideoConfig();
  let offset = 0;

  return (
    <AbsoluteFill>
      {audioSrc ? <Audio src={audioSrc} /> : null}
      {scenes.map((scene, idx) => {
        const durationInFrames = Math.max(1, Math.round((scene.duration_sec || 5) * fps));
        const from = offset;
        offset += durationInFrames;
        return (
          <Sequence key={`${scene.label}-${idx}`} from={from} durationInFrames={durationInFrames}>
            <SceneSlide scene={scene} repoName={repo_name} hook={hook} />
          </Sequence>
        );
      })}
    </AbsoluteFill>
  );
};
