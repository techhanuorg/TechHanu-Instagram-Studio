import React from 'react';
import { interpolate, spring, useCurrentFrame, useVideoConfig } from 'remotion';

export type BrollKind = 'whatsapp_chat' | 'pos_billing' | 'thermal_receipt' | 'roi_chart';

export interface BrollData {
  business_name?: string;
  customer_msg?: string;
  bot_reply?: string;
  order_items?: Array<{ name: string; qty: number; price: number }>;
  total_inr?: number;
  roi_before_label?: string;
  roi_after_label?: string;
  roi_gain_text?: string;
}

const CardShell: React.FC<{
  title: string;
  badge: string;
  accent: string;
  children: React.ReactNode;
}> = ({ title, badge, accent, children }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const pop = spring({ frame, fps, config: { damping: 14, stiffness: 140 } });
  const scale = interpolate(pop, [0, 1], [0.9, 1]);
  const opacity = interpolate(frame, [0, 8], [0, 1], { extrapolateRight: 'clamp' });

  return (
    <div
      style={{
        opacity,
        transform: `scale(${scale})`,
        width: '100%',
        background: 'rgba(10, 15, 28, 0.94)',
        border: `2px solid ${accent}55`,
        borderRadius: 34,
        padding: '34px 36px',
        boxShadow: `0 28px 80px rgba(0,0,0,0.65), 0 0 40px ${accent}22`,
      }}
    >
      <div
        style={{
          display: 'flex',
          justifyContent: 'space-between',
          alignItems: 'center',
          marginBottom: 24,
        }}
      >
        <div style={{ fontSize: 28, fontWeight: 800, color: '#f8fafc', letterSpacing: 0.4 }}>
          {title}
        </div>
        <div
          style={{
            fontSize: 21,
            fontWeight: 800,
            color: '#020617',
            backgroundColor: accent,
            padding: '8px 18px',
            borderRadius: 999,
            textTransform: 'uppercase',
            letterSpacing: 1,
          }}
        >
          {badge}
        </div>
      </div>
      {children}
    </div>
  );
};

export const WhatsAppBroll: React.FC<{ data: BrollData }> = ({ data }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();

  const msg1Spring = spring({ frame: Math.max(0, frame - 4), fps, config: { damping: 15 } });
  const msg2Spring = spring({ frame: Math.max(0, frame - 24), fps, config: { damping: 15 } });
  const statusSpring = spring({ frame: Math.max(0, frame - 42), fps, config: { damping: 14 } });

  const biz = data.business_name || 'Chai & Bites Cafe';
  const custMsg = data.customer_msg || 'Bhaiya 2 Cold Coffee aur 1 Paneer Wrap table 4 pe bhej do!';
  const botMsg =
    data.bot_reply ||
    `Order Confirmed ✅ KOT #42 kitchen me gaya! Total ₹${data.total_inr || 480} • UPI link attached.`;

  return (
    <CardShell title={biz} badge="WhatsApp AI Bot • 1.2s" accent="#22c55e">
      <div
        style={{
          background: '#0b141a',
          borderRadius: 24,
          padding: 26,
          display: 'flex',
          flexDirection: 'column',
          gap: 18,
          border: '1px solid rgba(255,255,255,0.08)',
        }}
      >
        <div
          style={{
            alignSelf: 'flex-start',
            maxWidth: '84%',
            background: '#202c33',
            color: '#e9edef',
            padding: '18px 22px',
            borderRadius: '20px 20px 20px 4px',
            fontSize: 28,
            lineHeight: 1.35,
            transform: `translateY(${interpolate(msg1Spring, [0, 1], [24, 0])}px)`,
            opacity: msg1Spring,
          }}
        >
          {custMsg}
          <div style={{ fontSize: 18, color: '#8696a0', marginTop: 6, textAlign: 'right' }}>
            11:04 AM
          </div>
        </div>

        <div
          style={{
            alignSelf: 'flex-end',
            maxWidth: '88%',
            background: '#005c4b',
            color: '#ffffff',
            padding: '18px 22px',
            borderRadius: '20px 20px 4px 20px',
            fontSize: 28,
            lineHeight: 1.35,
            transform: `translateY(${interpolate(msg2Spring, [0, 1], [24, 0])}px)`,
            opacity: msg2Spring,
            border: '1px solid rgba(34,197,94,0.45)',
          }}
        >
          <div style={{ fontSize: 19, fontWeight: 800, color: '#86efac', marginBottom: 6 }}>
            ⚡ TECHHANU AI AGENT
          </div>
          {botMsg}
          <div style={{ fontSize: 18, color: '#a7f3d0', marginTop: 8, textAlign: 'right' }}>
            11:04 AM ✓✓
          </div>
        </div>

        <div
          style={{
            opacity: statusSpring,
            transform: `scale(${interpolate(statusSpring, [0, 1], [0.92, 1])})`,
            background: 'rgba(34, 197, 94, 0.16)',
            border: '1px solid #22c55e',
            borderRadius: 16,
            padding: '14px 20px',
            display: 'flex',
            justifyContent: 'space-between',
            alignItems: 'center',
            fontSize: 24,
            fontWeight: 700,
            color: '#86efac',
          }}
        >
          <span>🧾 Auto-Synced to POS + KOT</span>
          <span>₹{data.total_inr || 480} PAID</span>
        </div>
      </div>
    </CardShell>
  );
};

export const PosBillingBroll: React.FC<{ data: BrollData }> = ({ data }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const items = data.order_items && data.order_items.length > 0
    ? data.order_items
    : [
        { name: 'Cold Coffee', qty: 2, price: 240 },
        { name: 'Paneer Tikka Wrap', qty: 1, price: 190 },
        { name: 'GST (5%)', qty: 1, price: 22 },
      ];
  const total = data.total_inr || items.reduce((s, it) => s + it.price, 0);
  const pulse = spring({ frame: Math.max(0, frame - 32), fps, config: { damping: 12 } });

  return (
    <CardShell title={data.business_name || 'TechHanu Smart POS'} badge="3-Tap Billing" accent="#38bdf8">
      <div style={{ display: 'flex', gap: 18 }}>
        <div style={{ flex: 1, display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 12 }}>
          {['T-01 Free', 'T-02 Busy', 'T-03 Free', 'T-04 KOT'].map((tbl, i) => (
            <div
              key={tbl}
              style={{
                padding: '18px 14px',
                borderRadius: 18,
                background: i === 3 ? 'rgba(56,189,248,0.22)' : 'rgba(30,41,59,0.75)',
                border: i === 3 ? '2px solid #38bdf8' : '1px solid rgba(148,163,184,0.2)',
                fontSize: 22,
                fontWeight: 700,
                color: i === 3 ? '#38bdf8' : '#cbd5e1',
                textAlign: 'center',
              }}
            >
              {tbl}
            </div>
          ))}
        </div>

        <div
          style={{
            flex: 1.35,
            background: '#020617',
            borderRadius: 20,
            padding: 20,
            border: '1px solid rgba(148,163,184,0.2)',
            display: 'flex',
            flexDirection: 'column',
            gap: 10,
          }}
        >
          {items.slice(0, 3).map((item, idx) => (
            <div
              key={`${item.name}-${idx}`}
              style={{
                display: 'flex',
                justifyContent: 'space-between',
                fontSize: 23,
                color: '#e2e8f0',
                borderBottom: '1px dashed rgba(148,163,184,0.2)',
                paddingBottom: 8,
              }}
            >
              <span>
                {item.qty}× {item.name}
              </span>
              <span style={{ fontWeight: 700 }}>₹{item.price}</span>
            </div>
          ))}
          <div
            style={{
              marginTop: 6,
              display: 'flex',
              justifyContent: 'space-between',
              fontSize: 28,
              fontWeight: 800,
              color: '#38bdf8',
            }}
          >
            <span>TOTAL</span>
            <span>₹{total}</span>
          </div>
          <div
            style={{
              marginTop: 6,
              background: '#22c55e',
              color: '#020617',
              textAlign: 'center',
              padding: '12px 14px',
              borderRadius: 14,
              fontSize: 22,
              fontWeight: 900,
              transform: `scale(${interpolate(pulse, [0, 0.5, 1], [1, 1.06, 1])})`,
            }}
          >
            ⚡ KOT PRINTED + WHATSAPP BILL SENT
          </div>
        </div>
      </div>
    </CardShell>
  );
};

export const ThermalReceiptBroll: React.FC<{ data: BrollData }> = ({ data }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const slideY = interpolate(
    spring({ frame, fps, config: { damping: 16, stiffness: 90 } }),
    [0, 1],
    [120, 0]
  );
  const stampScale = spring({ frame: Math.max(0, frame - 26), fps, config: { damping: 10 } });
  const total = data.total_inr || 649;

  return (
    <CardShell title="Zero-Leakage Thermal Flow" badge="80mm GST Bill" accent="#facc15">
      <div style={{ display: 'flex', justifyContent: 'center', position: 'relative', overflow: 'hidden' }}>
        <div
          style={{
            transform: `translateY(${slideY}px)`,
            width: '78%',
            background: '#f8fafc',
            color: '#0f172a',
            borderRadius: 16,
            padding: '26px 28px',
            fontFamily: 'monospace',
            boxShadow: '0 20px 50px rgba(0,0,0,0.5)',
          }}
        >
          <div style={{ textAlign: 'center', fontWeight: 900, fontSize: 26 }}>
            {data.business_name || 'TECHHANU DEMO OUTLET'}
          </div>
          <div style={{ textAlign: 'center', fontSize: 19, color: '#475569', marginBottom: 14 }}>
            GSTIN: 09AABCT1234F1Z5 • INV #2049
          </div>
          <div style={{ borderTop: '2px dashed #94a3b8', paddingTop: 12, fontSize: 22 }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: 6 }}>
              <span>1. Signature Combo</span>
              <span>₹{Math.round(total * 0.65)}</span>
            </div>
            <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: 6 }}>
              <span>2. Add-On Upsell</span>
              <span>₹{Math.round(total * 0.3)}</span>
            </div>
            <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: 10 }}>
              <span>CGST + SGST (5%)</span>
              <span>₹{Math.round(total * 0.05)}</span>
            </div>
          </div>
          <div
            style={{
              borderTop: '2px solid #0f172a',
              paddingTop: 10,
              display: 'flex',
              justifyContent: 'space-between',
              fontSize: 28,
              fontWeight: 900,
            }}
          >
            <span>UPI PAID</span>
            <span>₹{total}</span>
          </div>
        </div>

        <div
          style={{
            position: 'absolute',
            right: 40,
            bottom: 32,
            transform: `scale(${stampScale}) rotate(-10deg)`,
            border: '4px solid #16a34a',
            color: '#16a34a',
            background: 'rgba(240, 253, 244, 0.96)',
            padding: '10px 22px',
            borderRadius: 14,
            fontSize: 28,
            fontWeight: 900,
          }}
        >
          ✓ SYNCED TO OWNER APP
        </div>
      </div>
    </CardShell>
  );
};

export const RoiChartBroll: React.FC<{ data: BrollData }> = ({ data }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const bar1 = spring({ frame: Math.max(0, frame - 4), fps, config: { damping: 14 } });
  const bar2 = spring({ frame: Math.max(0, frame - 14), fps, config: { damping: 13 } });

  return (
    <CardShell title="30-Day Business Impact" badge="Verified ROI" accent="#a855f7">
      <div style={{ display: 'flex', flexDirection: 'column', gap: 22 }}>
        <div>
          <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: 24, marginBottom: 8, color: '#cbd5e1' }}>
            <span>{data.roi_before_label || 'Manual Register + Aggregator Fees'}</span>
            <span style={{ color: '#f87171', fontWeight: 800 }}>-₹32,000 / mo leak</span>
          </div>
          <div style={{ height: 34, background: '#1e293b', borderRadius: 999, overflow: 'hidden' }}>
            <div
              style={{
                width: `${Math.round(38 * bar1)}%`,
                height: '100%',
                background: 'linear-gradient(90deg, #ef4444, #f97316)',
                borderRadius: 999,
              }}
            />
          </div>
        </div>

        <div>
          <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: 24, marginBottom: 8, color: '#f8fafc' }}>
            <span>{data.roi_after_label || 'TechHanu AI + WhatsApp + POS'}</span>
            <span style={{ color: '#4ade80', fontWeight: 800 }}>
              {data.roi_gain_text || '+₹68,500 / mo extra profit'}
            </span>
          </div>
          <div style={{ height: 40, background: '#1e293b', borderRadius: 999, overflow: 'hidden' }}>
            <div
              style={{
                width: `${Math.round(92 * bar2)}%`,
                height: '100%',
                background: 'linear-gradient(90deg, #22c55e, #38bdf8)',
                borderRadius: 999,
                boxShadow: '0 0 24px rgba(34,197,94,0.45)',
              }}
            />
          </div>
        </div>
      </div>
    </CardShell>
  );
};

export const BrollOverlaySwitcher: React.FC<{ kind: BrollKind; data: BrollData }> = ({
  kind,
  data,
}) => {
  switch (kind) {
    case 'whatsapp_chat':
      return <WhatsAppBroll data={data} />;
    case 'pos_billing':
      return <PosBillingBroll data={data} />;
    case 'thermal_receipt':
      return <ThermalReceiptBroll data={data} />;
    case 'roi_chart':
      return <RoiChartBroll data={data} />;
    default:
      return <WhatsAppBroll data={data} />;
  }
};
