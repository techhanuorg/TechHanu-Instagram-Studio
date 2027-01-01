import React from "react";
import { interpolate, spring, useCurrentFrame, useVideoConfig } from "remotion";

export interface ProductUiData {
  business_name?: string;
  customer_msg?: string;
  bot_reply?: string;
  kds_items?: Array<{ item: string; qty: number; amount: number }>;
  total_inr?: number;
  kpi_before?: string;
  kpi_after?: string;
}

const HardwareBezel: React.FC<{
  title: string;
  subtitle: string;
  children: React.ReactNode;
}> = ({ title, subtitle, children }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const enter = spring({ frame, fps, config: { damping: 20, stiffness: 130 } });
  const translateY = interpolate(enter, [0, 1], [28, 0]);
  const opacity = interpolate(frame, [0, 6], [0, 1], { extrapolateRight: "clamp" });

  // Subtle handheld tracking drift to blend with real-world camera shake
  const driftX = Math.sin(frame * 0.11) * 2.5;
  const driftY = Math.cos(frame * 0.09) * 2.0;

  return (
    <div
      style={{
        opacity,
        transform: `perspective(1200px) rotateY(-3deg) rotateX(1.5deg) translate3d(${driftX}px, ${translateY + driftY}px, 0)`,
        width: "100%",
        background: "rgba(18, 22, 26, 0.92)",
        border: "1.5px solid rgba(244, 241, 234, 0.18)",
        borderRadius: 24,
        padding: "26px 28px",
        boxShadow: "0 28px 65px rgba(0, 0, 0, 0.68), inset 0 1px 0 rgba(255,255,255,0.08)",
      }}
    >
      <div
        style={{
          display: "flex",
          justifyContent: "space-between",
          alignItems: "center",
          borderBottom: "1px solid rgba(244,241,234,0.12)",
          paddingBottom: 14,
          marginBottom: 18,
        }}
      >
        <div>
          <div style={{ fontSize: 25, fontWeight: 700, color: "#F4F1EA", letterSpacing: -0.2 }}>
            {title}
          </div>
          <div style={{ fontSize: 18, color: "#9CA3AF", marginTop: 2 }}>{subtitle}</div>
        </div>
        <div
          style={{
            fontSize: 17,
            fontWeight: 700,
            color: "#12161A",
            background: "#E09F3E",
            padding: "6px 14px",
            borderRadius: 6,
            letterSpacing: 0.8,
          }}
        >
          TECHHANU OS
        </div>
      </div>
      {children}
    </div>
  );
};

export const ProductShowcaseOverlay: React.FC<{
  uiType: string;
  data: ProductUiData;
}> = ({ uiType, data }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();

  const biz = data.business_name || "Aarav Kitchen & Cafe";
  const items =
    data.kds_items && data.kds_items.length > 0
      ? data.kds_items
      : [
          { item: "Cold Coffee", qty: 2, amount: 280 },
          { item: "Paneer Grill", qty: 1, amount: 190 },
        ];
  const total = data.total_inr || items.reduce((acc, it) => acc + it.amount, 0);

  if (uiType === "whatsapp_flow" || uiType === "growth_review_funnel") {
    const bubble1 = spring({ frame: Math.max(0, frame - 2), fps, config: { damping: 18 } });
    const bubble2 = spring({ frame: Math.max(0, frame - 14), fps, config: { damping: 18 } });
    return (
      <HardwareBezel title={biz} subtitle="WhatsApp Business Automation">
        <div style={{ display: "flex", flexDirection: "column", gap: 14 }}>
          <div
            style={{
              alignSelf: "flex-start",
              maxWidth: "82%",
              background: "#262D31",
              color: "#E9EDEF",
              padding: "14px 18px",
              borderRadius: "14px 14px 14px 4px",
              fontSize: 23,
              lineHeight: 1.35,
              opacity: bubble1,
            }}
          >
            {data.customer_msg || "Bhaiya table 4 par 2 Cold Coffee aur 1 Wrap bhej do"}
          </div>
          <div
            style={{
              alignSelf: "flex-end",
              maxWidth: "86%",
              background: "#134E4A",
              color: "#F4F1EA",
              padding: "14px 18px",
              borderRadius: "14px 14px 4px 14px",
              fontSize: 23,
              lineHeight: 1.35,
              border: "1px solid rgba(42,157,143,0.45)",
              opacity: bubble2,
            }}
          >
            {data.bot_reply || `Order Confirmed — KOT #48 synced. Total ₹${total} (UPI link sent).`}
          </div>
        </div>
      </HardwareBezel>
    );
  }

  if (uiType === "pos_kds_thermal") {
    return (
      <HardwareBezel title={biz} subtitle="POS • Kitchen KDS • 80mm Thermal KOT">
        <div style={{ display: "flex", gap: 18 }}>
          <div style={{ flex: 1.2, display: "flex", flexDirection: "column", gap: 10 }}>
            {items.slice(0, 2).map((it, i) => (
              <div
                key={`${it.item}-${i}`}
                style={{
                  display: "flex",
                  justifyContent: "space-between",
                  background: "rgba(255,255,255,0.04)",
                  padding: "12px 16px",
                  borderRadius: 10,
                  fontSize: 22,
                  color: "#F4F1EA",
                }}
              >
                <span>
                  {it.qty}× {it.item}
                </span>
                <span style={{ fontWeight: 700 }}>₹{it.amount}</span>
              </div>
            ))}
            <div
              style={{
                display: "flex",
                justifyContent: "space-between",
                paddingTop: 8,
                fontSize: 25,
                fontWeight: 700,
                color: "#E09F3E",
              }}
            >
              <span>UPI SETTLED</span>
              <span>₹{total}</span>
            </div>
          </div>

          <div
            style={{
              flex: 0.9,
              background: "#F4F1EA",
              color: "#12161A",
              borderRadius: 10,
              padding: "14px 16px",
              fontFamily: "monospace",
              fontSize: 18,
            }}
          >
            <div style={{ fontWeight: 800, borderBottom: "1px dashed #64748B", paddingBottom: 6 }}>
              KOT #48 • TABLE 04
            </div>
            <div style={{ marginTop: 8 }}>STATUS: KITCHEN PREP</div>
            <div style={{ marginTop: 4, color: "#0F766E", fontWeight: 700 }}>✓ ZERO LEAKAGE</div>
          </div>
        </div>
      </HardwareBezel>
    );
  }

  return (
    <HardwareBezel
      title={biz}
      subtitle={uiType === "clinic_queue_bot" ? "OPD Token & Clinic Queue" : "Custom CRM & Branch ERP"}
    >
      <div style={{ display: "flex", gap: 16 }}>
        <div
          style={{
            flex: 1,
            background: "rgba(255,255,255,0.04)",
            borderLeft: "4px solid #C2410C",
            borderRadius: 10,
            padding: "14px 16px",
          }}
        >
          <div style={{ fontSize: 16, color: "#9CA3AF", textTransform: "uppercase" }}>Before</div>
          <div style={{ fontSize: 22, fontWeight: 700, color: "#F4F1EA", marginTop: 6 }}>
            {data.kpi_before || "Manual Register Delays"}
          </div>
        </div>
        <div
          style={{
            flex: 1,
            background: "rgba(42,157,143,0.14)",
            borderLeft: "4px solid #2A9D8F",
            borderRadius: 10,
            padding: "14px 16px",
          }}
        >
          <div style={{ fontSize: 16, color: "#99F6E4", textTransform: "uppercase" }}>TechHanu</div>
          <div style={{ fontSize: 22, fontWeight: 700, color: "#F4F1EA", marginTop: 6 }}>
            {data.kpi_after || "Live Automated Sync"}
          </div>
        </div>
      </div>
    </HardwareBezel>
  );
};
