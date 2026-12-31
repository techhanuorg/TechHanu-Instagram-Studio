import React from 'react';
import {
  AbsoluteFill,
  Audio,
  Img,
  Loop,
  OffthreadVideo,
  Sequence,
  interpolate,
  spring,
  staticFile,
  useCurrentFrame,
  useVideoConfig,
} from 'remotion';
import { BrollData, BrollKind, BrollOverlaySwitcher } from './components/BrollOverlays';
import { KineticCaptions, TimedWord } from './components/KineticCaptions';
import { OutroCard } from './components/OutroCard';

export interface ReelBeat {
  label: string;
  headline: string;
  broll_kind: BrollKind | 'founder_focus';
  start_sec: number;
  end_sec: number;
}

export interface TechReelProps {
  topic: string;
  vertical: string;
  hook: string;
  cta_keyword?: string;
  avatarMode: 'heygen' | 'fallback_founder';
  hasHeygenClip?: boolean;
  hasFounderVideo?: boolean;
  hasFounderPhoto?: boolean;
  hasBlenderBg?: boolean;
  hasAudio?: boolean;
  hasSfx?: boolean;
  audioDurationSec: number;
  words: TimedWord[];
  beats: ReelBeat[];
  brollData: BrollData;
}

export const TechReel: React.FC<TechReelProps> = ({
  topic,
  vertical,
  hook,
  cta_keyword = 'DEMO',
  avatarMode,
  hasHeygenClip = false,
  hasFounderVideo = true,
  hasFounderPhoto = true,
  hasBlenderBg = false,
  hasAudio = true,
  hasSfx = true,
  audioDurationSec,
  words,
  beats,
  brollData,
}) => {
  const frame = useCurrentFrame();
  const { fps, durationInFrames } = useVideoConfig();
  const currentSec = frame / fps;

  const outroDurationFrames = Math.round(fps * 2.5);
  const outroStartFrame = Math.max(Math.round(audioDurationSec * fps), durationInFrames - outroDurationFrames);

  // Vaibhav Sisinty-style punch-in zoom & subtle reframe every 3.0 seconds
  const cutLenFrames = Math.round(fps * 3.0);
  const cutIndex = Math.floor(frame / cutLenFrames);
  const cutLocalFrame = frame % cutLenFrames;
  const punchSpring = spring({
    frame: cutLocalFrame,
    fps,
    config: { damping: 18, stiffness: 120 },
  });
  const isPunchedIn = cutIndex % 2 === 1;
  const cameraZoom = isPunchedIn
    ? interpolate(punchSpring, [0, 1], [1.03, 1.13])
    : interpolate(punchSpring, [0, 1], [1.06, 1.0]);
  const panX = isPunchedIn ? (cutIndex % 4 === 1 ? -14 : 14) : 0;

  // Active beat & B-roll cutaway state
  const activeBeat = beats.find((b) => currentSec >= b.start_sec && currentSec < b.end_sec);
  const showBroll = Boolean(activeBeat && activeBeat.broll_kind !== 'founder_focus');

  // Voice activity indicator for fallback founder ring
  const isSpeaking = words.some((w) => currentSec >= w.start && currentSec <= w.end);
  const floatY = Math.sin((frame / fps) * 2.1) * 7;

  const useHeygen = avatarMode === 'heygen' && hasHeygenClip;

  return (
    <AbsoluteFill
      style={{
        backgroundColor: '#050814',
        fontFamily: 'Inter, Segoe UI, system-ui, sans-serif',
        color: '#f8fafc',
        overflow: 'hidden',
      }}
    >
      {/* Master Voiceover Audio */}
      {hasAudio ? <Audio src={staticFile('media/voiceover.mp3')} /> : null}

      {/* Synced Subtle SFX on B-roll transitions */}
      {hasSfx
        ? beats
            .filter((b) => b.broll_kind !== 'founder_focus')
            .map((b, idx) => {
              const startFrame = Math.max(1, Math.round(b.start_sec * fps));
              return (
                <React.Fragment key={`sfx-${b.label}-${idx}`}>
                  <Sequence from={startFrame} durationInFrames={Math.round(fps * 0.4)}>
                    <Audio src={staticFile('media/whoosh.wav')} volume={0.32} />
                  </Sequence>
                  <Sequence from={startFrame + Math.round(fps * 0.7)} durationInFrames={Math.round(fps * 0.4)}>
                    <Audio
                      src={staticFile(
                        b.broll_kind === 'whatsapp_chat' ? 'media/notify.wav' : 'media/click.wav'
                      )}
                      volume={0.28}
                    />
                  </Sequence>
                </React.Fragment>
              );
            })
        : null}

      {/* Studio Background Layer (Blender optional plate or Cyber Studio Grid) */}
      <AbsoluteFill>
        {hasBlenderBg ? (
          <OffthreadVideo
            src={staticFile('media/blender_bg.mp4')}
            muted
            style={{ width: '100%', height: '100%', objectFit: 'cover', opacity: 0.45 }}
          />
        ) : (
          <div
            style={{
              width: '100%',
              height: '100%',
              background:
                'radial-gradient(circle at 18% 18%, rgba(56,189,248,0.22), transparent 45%), radial-gradient(circle at 85% 80%, rgba(168,85,247,0.20), transparent 45%), #050814',
            }}
          />
        )}
        <div
          style={{
            position: 'absolute',
            inset: 0,
            backgroundImage:
              'linear-gradient(rgba(148,163,184,0.06) 1px, transparent 1px), linear-gradient(90deg, rgba(148,163,184,0.06) 1px, transparent 1px)',
            backgroundSize: '54px 54px',
          }}
        />
      </AbsoluteFill>

      {/* Talking-Head Layer: HeyGen Fullscreen Lip-Sync OR Polished 2.5D Founder Badge */}
      {useHeygen ? (
        <AbsoluteFill
          style={{
            transform: `scale(${showBroll ? 1.0 : cameraZoom}) translateX(${showBroll ? 0 : panX}px)`,
          }}
        >
          <OffthreadVideo
            src={staticFile('media/avatar_clip.mp4')}
            muted
            style={{ width: '100%', height: '100%', objectFit: 'cover' }}
          />
          <div
            style={{
              position: 'absolute',
              inset: 0,
              background:
                'linear-gradient(180deg, rgba(2,6,23,0.55) 0%, transparent 25%, transparent 62%, rgba(2,6,23,0.88) 100%)',
            }}
          />
        </AbsoluteFill>
      ) : (
        <AbsoluteFill
          style={{
            justifyContent: showBroll ? 'flex-start' : 'center',
            alignItems: 'center',
            paddingTop: showBroll ? 190 : 0,
          }}
        >
          <div
            style={{
              transform: `translateY(${floatY}px) scale(${showBroll ? 0.62 : cameraZoom * 0.96}) translateX(${panX}px)`,
              width: 780,
              height: 980,
              borderRadius: 46,
              overflow: 'hidden',
              border: `4px solid ${isSpeaking ? '#22c55e' : '#38bdf8'}`,
              boxShadow: isSpeaking
                ? '0 28px 90px rgba(0,0,0,0.75), 0 0 46px rgba(34,197,94,0.38)'
                : '0 28px 90px rgba(0,0,0,0.75), 0 0 36px rgba(56,189,248,0.28)',
              position: 'relative',
              background: '#0f172a',
            }}
          >
            {hasFounderVideo ? (
              <Loop durationInFrames={Math.round(27 * fps)}>
                <OffthreadVideo
                  src={staticFile('media/video_1.mp4')}
                  muted
                  style={{ width: '100%', height: '100%', objectFit: 'cover' }}
                />
              </Loop>
            ) : hasFounderPhoto ? (
              <Img
                src={staticFile('media/founder.jpg')}
                style={{ width: '100%', height: '100%', objectFit: 'cover' }}
              />
            ) : null}

            <div
              style={{
                position: 'absolute',
                left: 24,
                right: 24,
                bottom: 24,
                display: 'flex',
                justifyContent: 'space-between',
                alignItems: 'center',
                background: 'rgba(2, 6, 23, 0.84)',
                border: '1px solid rgba(148,163,184,0.28)',
                borderRadius: 20,
                padding: '14px 22px',
              }}
            >
              <div>
                <div style={{ fontSize: 26, fontWeight: 800, color: '#ffffff' }}>
                  TechHanu Founder
                </div>
                <div style={{ fontSize: 20, color: '#38bdf8', fontWeight: 600 }}>
                  {vertical}
                </div>
              </div>
              <div
                style={{
                  display: 'flex',
                  alignItems: 'center',
                  gap: 8,
                  fontSize: 20,
                  fontWeight: 800,
                  color: isSpeaking ? '#4ade80' : '#94a3b8',
                }}
              >
                <span
                  style={{
                    width: 12,
                    height: 12,
                    borderRadius: '50%',
                    background: isSpeaking ? '#22c55e' : '#64748b',
                  }}
                />
                LIVE VOICE
              </div>
            </div>
          </div>
        </AbsoluteFill>
      )}

      {/* Top Brand & Hook Header Bar (Instagram Safe Zone) */}
      <div
        style={{
          position: 'absolute',
          top: 86,
          left: 52,
          right: 52,
          display: 'flex',
          justifyContent: 'space-between',
          alignItems: 'center',
          zIndex: 25,
        }}
      >
        <div
          style={{
            display: 'flex',
            alignItems: 'center',
            gap: 14,
            background: 'rgba(2, 6, 23, 0.84)',
            border: '1px solid rgba(148,163,184,0.32)',
            padding: '14px 24px',
            borderRadius: 999,
            fontSize: 26,
            fontWeight: 800,
          }}
        >
          <span
            style={{
              width: 14,
              height: 14,
              borderRadius: '50%',
              background: '#22c55e',
              boxShadow: '0 0 14px #22c55e',
            }}
          />
          @techhanu.io
        </div>

        <div
          style={{
            background: 'rgba(250, 204, 21, 0.16)',
            border: '1.5px solid #facc15',
            color: '#facc15',
            padding: '12px 22px',
            borderRadius: 999,
            fontSize: 23,
            fontWeight: 800,
            textTransform: 'uppercase',
          }}
        >
          {activeBeat?.label || 'AUTOMATION DROP'}
        </div>
      </div>

      {/* Headline Banner when on Founder Focus */}
      {!showBroll && currentSec < audioDurationSec ? (
        <div
          style={{
            position: 'absolute',
            top: 175,
            left: 52,
            right: 52,
            background: 'rgba(2, 6, 23, 0.82)',
            borderLeft: '8px solid #facc15',
            borderRadius: 18,
            padding: '18px 26px',
            zIndex: 24,
          }}
        >
          <div style={{ fontSize: 22, color: '#38bdf8', fontWeight: 800, textTransform: 'uppercase' }}>
            {topic}
          </div>
          <div style={{ fontSize: 34, fontWeight: 800, color: '#ffffff', marginTop: 4 }}>
            {activeBeat?.headline || hook}
          </div>
        </div>
      ) : null}

      {/* Animated B-Roll Cutaway Overlay */}
      {showBroll && activeBeat ? (
        <div
          style={{
            position: 'absolute',
            left: 48,
            right: 48,
            top: useHeygen ? 520 : 815,
            zIndex: 26,
          }}
        >
          <BrollOverlaySwitcher
            kind={activeBeat.broll_kind as BrollKind}
            data={brollData}
          />
        </div>
      ) : null}

      {/* Dynamic Word-by-Word Kinetic Hinglish Captions */}
      {currentSec < audioDurationSec ? <KineticCaptions words={words} /> : null}

      {/* Outro Card */}
      <Sequence from={outroStartFrame} durationInFrames={durationInFrames - outroStartFrame}>
        <OutroCard ctaKeyword={cta_keyword} hasFounderPhoto={hasFounderPhoto} />
      </Sequence>
    </AbsoluteFill>
  );
};
