import React from "react";
import {
  AbsoluteFill,
  Audio,
  CalculateMetadataFunction,
  Img,
  OffthreadVideo,
  Sequence,
  interpolate,
  useCurrentFrame,
  useVideoConfig,
} from "remotion";
import { CaptionOverlay, WordCaption } from "../components/CaptionOverlay";
import { loadSpaceGrotesk } from "../lib/localFonts";
import { resolveAsset } from "../lib/resolveAsset";
import { ProductShowcaseOverlay, ProductUiData } from "./ProductShowcaseOverlay";

const { fontFamily } = loadSpaceGrotesk(["400", "500", "700"]);

export interface CinemaCut {
  cut_index: number;
  start_sec: number;
  end_sec: number;
  duration_sec: number;
  clip_file: string;
  lens: string;
  camera_move: string;
  playback_rate: number;
  transition: string;
  ui_overlay_mode: string;
}

export interface FoleyEvent {
  cue: string;
  file: string;
  start_sec: number;
  volume: number;
}

export interface TechHanuReelProps {
  [key: string]: unknown;
  topic: string;
  vertical: string;
  hook: string;
  ctaKeyword: string;
  colorGrade?: string;
  grainOpacity?: number;
  durationSec: number;
  cuts: CinemaCut[];
  captions: WordCaption[];
  uiShowcaseType?: string;
  productOverlay?: ProductUiData | null;
  audioFile?: string | null;
  roomToneFile?: string | null;
  foleyEvents?: FoleyEvent[];
}

export const calculateTechHanuReelMetadata: CalculateMetadataFunction<TechHanuReelProps> = ({
  props,
}) => {
  const dur = Math.max(15, Number(props.durationSec || 20) + 2.2);
  return {
    durationInFrames: Math.ceil(dur * 30),
    fps: 30,
    width: 1080,
    height: 1920,
  };
};

const CommercialShot: React.FC<{ cut: CinemaCut }> = ({ cut }) => {
  const frame = useCurrentFrame();
  const { durationInFrames } = useVideoConfig();

  // Subtle natural handheld micro-shake & optical push-in (zero synthetic bounce)
  const pushIn = interpolate(frame, [0, durationInFrames], [1.02, 1.075], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });
  const shakeX = Math.sin(frame * 0.27 + cut.cut_index) * 2.2;
  const shakeY = Math.cos(frame * 0.21 + cut.cut_index * 2) * 1.8;

  return (
    <AbsoluteFill style={{ backgroundColor: "#0E1216", overflow: "hidden" }}>
      {cut.clip_file ? (
        <OffthreadVideo
          muted
          src={resolveAsset(cut.clip_file)}
          playbackRate={cut.playback_rate || 1.0}
          style={{
            width: "100%",
            height: "100%",
            objectFit: "cover",
            transform: `scale(${pushIn}) translate3d(${shakeX}px, ${shakeY}px, 0)`,
            filter: "contrast(1.025) saturate(0.98) brightness(1.01)",
          }}
        />
      ) : null}

      {/* Kodak Teal-Graphite Commercial Contrast Scrim */}
      <AbsoluteFill
        style={{
          background:
            "linear-gradient(180deg, rgba(11,15,19,0.36) 0%, rgba(11,15,19,0.04) 32%, rgba(11,15,19,0.08) 66%, rgba(9,12,15,0.48) 100%)",
        }}
      />
    </AbsoluteFill>
  );
};

export const TechHanuCinemaReel: React.FC<TechHanuReelProps> = ({
  topic,
  vertical,
  hook,
  ctaKeyword,
  grainOpacity = 0.045,
  durationSec,
  cuts,
  captions,
  uiShowcaseType = "whatsapp_flow",
  productOverlay,
  audioFile,
  roomToneFile,
  foleyEvents = [],
}) => {
  const frame = useCurrentFrame();
  const { fps, durationInFrames } = useVideoConfig();
  const currentSec = frame / fps;

  const endCardStart = Math.round(durationSec * fps);
  const activeCut = cuts.find((c) => currentSec >= c.start_sec && currentSec < c.end_sec);
  const showUiShowcase = Boolean(
    activeCut && activeCut.ui_overlay_mode === "motion_tracked_device" && productOverlay
  );

  return (
    <AbsoluteFill
      style={{
        backgroundColor: "#0B0F13",
        fontFamily: `${fontFamily}, Inter, system-ui, sans-serif`,
        color: "#F4F1EA",
      }}
    >
      {/* Master Voiceover */}
      {audioFile ? <Audio src={resolveAsset(audioFile)} /> : null}

      {/* Subtle Room Tone Ambient Bed */}
      {roomToneFile ? <Audio src={resolveAsset(roomToneFile)} volume={0.14} loop /> : null}

      {/* Synced Foley SFX */}
      {foleyEvents.map((ev, idx) => {
        const startFrame = Math.max(0, Math.round(ev.start_sec * fps));
        if (startFrame >= durationInFrames) return null;
        return (
          <Sequence
            key={`${ev.cue}-${idx}`}
            from={startFrame}
            durationInFrames={Math.round(fps * 0.6)}
          >
            <Audio src={resolveAsset(ev.file)} volume={ev.volume ?? 0.28} />
          </Sequence>
        );
      })}

      {/* 1.2s–2.0s Commercial Film Cuts */}
      {cuts.map((cut) => {
        const from = Math.max(0, Math.round(cut.start_sec * fps));
        const len = Math.max(12, Math.round(cut.duration_sec * fps));
        return (
          <Sequence key={`cut-${cut.cut_index}`} from={from} durationInFrames={len}>
            <CommercialShot cut={cut} />
          </Sequence>
        );
      })}

      {/* Minimal Commercial Header (Safe Zone) */}
      {currentSec < durationSec ? (
        <div
          style={{
            position: "absolute",
            top: 86,
            left: 52,
            right: 52,
            display: "flex",
            justifyContent: "space-between",
            alignItems: "center",
            zIndex: 20,
          }}
        >
          <div
            style={{
              background: "rgba(15, 19, 24, 0.78)",
              border: "1px solid rgba(244,241,234,0.22)",
              padding: "10px 20px",
              borderRadius: 8,
              fontSize: 22,
              fontWeight: 700,
              letterSpacing: 0.4,
            }}
          >
            techhanu.io
          </div>
          <div
            style={{
              background: "rgba(15, 19, 24, 0.78)",
              borderLeft: "4px solid #E09F3E",
              padding: "10px 18px",
              borderRadius: 6,
              fontSize: 20,
              fontWeight: 600,
              color: "#E5E7EB",
            }}
          >
            {vertical}
          </div>
        </div>
      ) : null}

      {/* Opening 2.5s Hook Title Bar */}
      {currentSec < 2.6 ? (
        <div
          style={{
            position: "absolute",
            top: 176,
            left: 52,
            right: 52,
            background: "rgba(12, 16, 20, 0.84)",
            borderLeft: "6px solid #E09F3E",
            padding: "18px 24px",
            borderRadius: 8,
            zIndex: 22,
          }}
        >
          <div style={{ fontSize: 18, color: "#E09F3E", fontWeight: 700, letterSpacing: 1.2 }}>
            {topic.toUpperCase()}
          </div>
          <div style={{ fontSize: 34, fontWeight: 700, lineHeight: 1.2, marginTop: 6 }}>
            {hook}
          </div>
        </div>
      ) : null}

      {/* Sleek Motion-Tracked Product Showcase Overlay */}
      {showUiShowcase && productOverlay && currentSec < durationSec ? (
        <div
          style={{
            position: "absolute",
            left: 48,
            right: 48,
            top: 480,
            zIndex: 24,
          }}
        >
          <ProductShowcaseOverlay uiType={uiShowcaseType} data={productOverlay} />
        </div>
      ) : null}

      {/* OpenMontage Center-Safe Dynamic Captions */}
      {currentSec < durationSec && captions.length > 0 ? (
        <CaptionOverlay
          words={captions}
          wordsPerPage={3}
          fontSize={48}
          color="#F4F1EA"
          highlightColor="#E09F3E"
          backgroundColor="rgba(12, 16, 20, 0.82)"
          bottomOffset={310}
          wordPop={{ scale: 1.08, damping: 18, stiffness: 200 }}
        />
      ) : null}

      {/* Clean End-Slate CTA */}
      {endCardStart < durationInFrames ? (
        <Sequence from={endCardStart} durationInFrames={durationInFrames - endCardStart}>
          <AbsoluteFill
            style={{
              backgroundColor: "#0E1216",
              justifyContent: "center",
              alignItems: "center",
              padding: "80px 64px",
              zIndex: 40,
            }}
          >
            <div
              style={{
                width: "100%",
                border: "1.5px solid rgba(244,241,234,0.22)",
                borderRadius: 20,
                padding: "56px 46px",
                background: "rgba(18, 23, 28, 0.96)",
                textAlign: "center",
              }}
            >
              <div style={{ fontSize: 22, color: "#E09F3E", fontWeight: 700, letterSpacing: 2 }}>
                TECHHANU • @TECHHANU.IO
              </div>
              <div style={{ fontSize: 58, fontWeight: 700, marginTop: 18, lineHeight: 1.1 }}>
                Comment or DM "{ctaKeyword}"
              </div>
              <div style={{ fontSize: 28, color: "#CBD5E1", marginTop: 22, lineHeight: 1.4 }}>
                WhatsApp Automation • Smart POS • Custom CRM & Clinic Systems
              </div>
            </div>
          </AbsoluteFill>
        </Sequence>
      ) : null}

      {/* Subtle 35mm Organic Grain Texture Overlay */}
      <AbsoluteFill
        style={{
          pointerEvents: "none",
          opacity: grainOpacity,
          backgroundImage:
            "repeating-radial-gradient(circle at 17% 32%, rgba(255,255,255,0.25) 0, rgba(0,0,0,0.2) 1px, transparent 2px)",
          mixBlendMode: "overlay",
          zIndex: 60,
        }}
      />
    </AbsoluteFill>
  );
};

export interface TechHanuThumbnailProps {
  [key: string]: unknown;
  headline: string;
  subline: string;
  badge: string;
  backgroundImage?: string | null;
  aspect?: "9:16" | "4:5";
}

export const TechHanuThumbnail: React.FC<TechHanuThumbnailProps> = ({
  headline,
  subline,
  badge,
  backgroundImage,
}) => {
  return (
    <AbsoluteFill
      style={{
        backgroundColor: "#0E1216",
        fontFamily: `${fontFamily}, Inter, system-ui, sans-serif`,
        color: "#F4F1EA",
        justifyContent: "space-between",
        padding: "110px 64px 130px",
      }}
    >
      {backgroundImage ? (
        <Img
          src={resolveAsset(backgroundImage)}
          style={{
            position: "absolute",
            inset: 0,
            width: "100%",
            height: "100%",
            objectFit: "cover",
            filter: "contrast(1.1) saturate(0.88) brightness(0.62)",
          }}
        />
      ) : null}

      <AbsoluteFill
        style={{
          background:
            "linear-gradient(180deg, rgba(11,15,19,0.72) 0%, rgba(11,15,19,0.45) 45%, rgba(11,15,19,0.92) 100%)",
        }}
      />

      <div style={{ position: "relative", zIndex: 2, display: "flex", justifyContent: "space-between" }}>
        <div
          style={{
            background: "#E09F3E",
            color: "#111518",
            padding: "12px 24px",
            borderRadius: 6,
            fontSize: 24,
            fontWeight: 700,
            letterSpacing: 1.4,
          }}
        >
          {badge}
        </div>
        <div style={{ fontSize: 26, fontWeight: 700, color: "#F4F1EA", alignSelf: "center" }}>
          @techhanu.io
        </div>
      </div>

      <div style={{ position: "relative", zIndex: 2 }}>
        <div
          style={{
            borderLeft: "10px solid #E09F3E",
            paddingLeft: 32,
          }}
        >
          <div
            style={{
              fontSize: 94,
              fontWeight: 700,
              lineHeight: 1.02,
              letterSpacing: -2,
              textTransform: "uppercase",
              textShadow: "0 12px 36px rgba(0,0,0,0.85)",
            }}
          >
            {headline}
          </div>
          <div
            style={{
              fontSize: 38,
              color: "#E5E7EB",
              marginTop: 22,
              fontWeight: 500,
            }}
          >
            {subline}
          </div>
        </div>
      </div>

      <div
        style={{
          position: "relative",
          zIndex: 2,
          display: "flex",
          justifyContent: "space-between",
          borderTop: "1px solid rgba(244,241,234,0.22)",
          paddingTop: 24,
          fontSize: 24,
          color: "#CBD5E1",
          fontWeight: 600,
        }}
      >
        <span>TECHHANU COMMERCIAL CASE STUDY</span>
        <span style={{ color: "#E09F3E" }}>WATCH NOW →</span>
      </div>
    </AbsoluteFill>
  );
};

export interface TechHanuFeedSlideProps {
  [key: string]: unknown;
  slideIndex: number;
  totalSlides: number;
  eyebrow: string;
  headline: string;
  body: string;
  metricBox: string;
  backgroundImage?: string | null;
}

export const TechHanuFeedSlide: React.FC<TechHanuFeedSlideProps> = ({
  slideIndex,
  totalSlides,
  eyebrow,
  headline,
  body,
  metricBox,
  backgroundImage,
}) => {
  return (
    <AbsoluteFill
      style={{
        backgroundColor: "#111519",
        fontFamily: `${fontFamily}, Inter, system-ui, sans-serif`,
        color: "#F4F1EA",
        padding: "70px 64px",
        justifyContent: "space-between",
      }}
    >
      {backgroundImage ? (
        <Img
          src={resolveAsset(backgroundImage)}
          style={{
            position: "absolute",
            inset: 0,
            width: "100%",
            height: "100%",
            objectFit: "cover",
            opacity: 0.24,
            filter: "saturate(0.75) contrast(1.1)",
          }}
        />
      ) : null}

      <div style={{ position: "relative", zIndex: 2, display: "flex", justifyContent: "space-between" }}>
        <div style={{ fontSize: 26, fontWeight: 700 }}>@techhanu.io</div>
        <div
          style={{
            border: "1px solid rgba(244,241,234,0.28)",
            padding: "8px 18px",
            borderRadius: 6,
            fontSize: 22,
            fontWeight: 700,
            color: "#E09F3E",
          }}
        >
          {slideIndex} / {totalSlides}
        </div>
      </div>

      <div
        style={{
          position: "relative",
          zIndex: 2,
          background: "rgba(17, 21, 25, 0.9)",
          border: "1.5px solid rgba(244,241,234,0.18)",
          borderRadius: 18,
          padding: "56px 48px",
        }}
      >
        <div style={{ fontSize: 22, fontWeight: 700, color: "#E09F3E", letterSpacing: 1.8 }}>
          {eyebrow}
        </div>
        <div style={{ fontSize: 60, fontWeight: 700, lineHeight: 1.08, marginTop: 18 }}>
          {headline}
        </div>
        <div style={{ fontSize: 33, color: "#D1D5DB", lineHeight: 1.42, marginTop: 26 }}>
          {body}
        </div>
        <div
          style={{
            marginTop: 34,
            background: "rgba(224, 159, 62, 0.14)",
            borderLeft: "6px solid #E09F3E",
            padding: "20px 26px",
            fontSize: 29,
            fontWeight: 700,
          }}
        >
          {metricBox}
        </div>
      </div>

      <div
        style={{
          position: "relative",
          zIndex: 2,
          display: "flex",
          justifyContent: "space-between",
          fontSize: 23,
          color: "#9CA3AF",
          fontWeight: 600,
        }}
      >
        <span>WhatsApp AI • Smart POS • Custom CRM/ERP</span>
        <span style={{ color: "#E09F3E" }}>
          {slideIndex === totalSlides ? "SAVE & DM 'DEMO'" : "SWIPE →"}
        </span>
      </div>
    </AbsoluteFill>
  );
};

export interface TechHanuStoryProps {
  [key: string]: unknown;
  tag: string;
  headline: string;
  subtext: string;
  pollQuestion: string;
  pollOptions: string[];
  backgroundImage?: string | null;
}

export const TechHanuStory: React.FC<TechHanuStoryProps> = ({
  tag,
  headline,
  subtext,
  pollQuestion,
  pollOptions,
  backgroundImage,
}) => {
  return (
    <AbsoluteFill
      style={{
        backgroundColor: "#0E1216",
        fontFamily: `${fontFamily}, Inter, system-ui, sans-serif`,
        color: "#F4F1EA",
        padding: "130px 64px",
        justifyContent: "space-between",
      }}
    >
      {backgroundImage ? (
        <Img
          src={resolveAsset(backgroundImage)}
          style={{
            position: "absolute",
            inset: 0,
            width: "100%",
            height: "100%",
            objectFit: "cover",
            opacity: 0.3,
          }}
        />
      ) : null}

      <div style={{ position: "relative", zIndex: 2, display: "flex", justifyContent: "space-between" }}>
        <div
          style={{
            background: "#E09F3E",
            color: "#111518",
            padding: "10px 20px",
            borderRadius: 6,
            fontSize: 22,
            fontWeight: 700,
          }}
        >
          {tag}
        </div>
        <div style={{ fontSize: 24, fontWeight: 700 }}>@techhanu.io</div>
      </div>

      <div
        style={{
          position: "relative",
          zIndex: 2,
          background: "rgba(15, 19, 24, 0.92)",
          border: "1.5px solid rgba(244,241,234,0.2)",
          borderRadius: 20,
          padding: "48px 42px",
        }}
      >
        <div style={{ fontSize: 56, fontWeight: 700, lineHeight: 1.1 }}>{headline}</div>
        <div style={{ fontSize: 32, color: "#D1D5DB", marginTop: 22, lineHeight: 1.4 }}>
          {subtext}
        </div>

        <div
          style={{
            marginTop: 42,
            background: "#1A2026",
            borderRadius: 16,
            padding: "28px 26px",
            border: "1px solid rgba(244,241,234,0.16)",
          }}
        >
          <div style={{ fontSize: 28, fontWeight: 700, marginBottom: 18 }}>{pollQuestion}</div>
          {pollOptions.map((opt, idx) => (
            <div
              key={`${opt}-${idx}`}
              style={{
                background: idx === 0 ? "#E09F3E" : "rgba(255,255,255,0.08)",
                color: idx === 0 ? "#111518" : "#F4F1EA",
                padding: "16px 22px",
                borderRadius: 10,
                fontSize: 25,
                fontWeight: 700,
                marginTop: 12,
                textAlign: "center",
              }}
            >
              {opt}
            </div>
          ))}
        </div>
      </div>

      <div style={{ position: "relative", zIndex: 2, textAlign: "center", fontSize: 26, color: "#E09F3E", fontWeight: 700 }}>
        REPLY "DEMO" TO THIS STORY
      </div>
    </AbsoluteFill>
  );
};
