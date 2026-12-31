import React from 'react';
import { Composition } from 'remotion';
import { TechReel, TechReelProps } from './TechReel';

export const RemotionRoot: React.FC = () => {
  return (
    <Composition
      id="TechReel"
      component={TechReel}
      fps={30}
      width={1080}
      height={1920}
      durationInFrames={30 * 28}
      calculateMetadata={({ props }) => {
        const dur = Number((props as Record<string, unknown>).audioDurationSec || 25);
        const totalSec = Math.max(10, dur + 2.5);
        return {
          durationInFrames: Math.ceil(totalSec * 30),
        };
      }}
      defaultProps={
        {
          topic: 'Cafe WhatsApp + POS Automation',
          vertical: 'Cafe & Coffee Shop',
          hook: 'Staff ke bina 3x fast orders kaise lein?',
          cta_keyword: 'DEMO',
          avatarMode: 'fallback_founder',
          hasHeygenClip: false,
          hasFounderVideo: true,
          hasFounderPhoto: true,
          hasBlenderBg: false,
          hasAudio: false,
          hasSfx: false,
          audioDurationSec: 24,
          words: [
            { word: 'Staff', start: 0.1, end: 0.45, highlight: true },
            { word: 'ke', start: 0.45, end: 0.7, highlight: false },
            { word: 'bina', start: 0.7, end: 1.0, highlight: false },
            { word: '3x', start: 1.0, end: 1.4, highlight: true },
            { word: 'WhatsApp', start: 1.4, end: 2.0, highlight: true },
            { word: 'orders!', start: 2.0, end: 2.6, highlight: true },
          ],
          beats: [
            {
              label: 'HOOK',
              headline: 'Stop Losing Walk-In Orders!',
              broll_kind: 'founder_focus',
              start_sec: 0,
              end_sec: 3.5,
            },
            {
              label: 'WHATSAPP AI',
              headline: '2-Second Hinglish Order Bot',
              broll_kind: 'whatsapp_chat',
              start_sec: 3.5,
              end_sec: 9.5,
            },
            {
              label: 'SMART POS',
              headline: 'Instant KOT + UPI Billing',
              broll_kind: 'pos_billing',
              start_sec: 9.5,
              end_sec: 15.5,
            },
            {
              label: 'THERMAL FLOW',
              headline: 'Zero-Leakage GST Receipt',
              broll_kind: 'thermal_receipt',
              start_sec: 15.5,
              end_sec: 20.0,
            },
            {
              label: 'ROI PROOF',
              headline: '+₹68,500/mo Extra Profit',
              broll_kind: 'roi_chart',
              start_sec: 20.0,
              end_sec: 24.0,
            },
          ],
          brollData: {
            business_name: 'Chai & Bites Cafe',
            customer_msg: 'Bhaiya 2 Cold Coffee aur 1 Paneer Wrap table 4 pe bhej do!',
            bot_reply: 'Order Confirmed ✅ KOT #42 kitchen me gaya! Total ₹480 • UPI link attached.',
            total_inr: 480,
          },
        } satisfies TechReelProps
      }
    />
  );
};
