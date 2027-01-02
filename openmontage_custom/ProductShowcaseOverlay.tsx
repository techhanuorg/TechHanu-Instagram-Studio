import React from "react";
import { interpolate, useCurrentFrame } from "remotion";

export interface ProductUiData {
  business_name?: string;
  customer_msg?: string;
  bot_reply?: string;
  kds_items?: Array<{ item: string; qty: number; amount: number }>;
  total_inr?: number;
  kpi_before?: string;
  kpi_after?: string;
}

/** A restrained editorial label over real footage, not a floating fake screen. */
export const ProductShowcaseOverlay: React.FC<{
  uiType: string;
  data: ProductUiData;
}> = ({ uiType }) => {
  const frame = useCurrentFrame();
  const opacity = interpolate(frame, [0, 7], [0, 1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });

  const copy =
    uiType === "pos_kds_thermal"
      ? "POS billing  /  kitchen KOT  /  UPI"
      : uiType === "clinic_queue_bot"
        ? "Patient enquiry  /  appointment  /  reminder"
        : uiType === "growth_review_funnel"
          ? "Review request  /  follow-up  /  repeat visit"
          : "WhatsApp enquiry  /  instant reply  /  booking";

  return (
    <div
      style={{
        opacity,
        display: "inline-flex",
        alignItems: "center",
        gap: 14,
        maxWidth: "100%",
        padding: "14px 20px",
        background: "rgba(9, 12, 15, 0.78)",
        borderLeft: "4px solid #D89A3B",
        color: "#F4F1EA",
        fontFamily: "Inter, system-ui, sans-serif",
        fontSize: 23,
        fontWeight: 600,
        letterSpacing: 0.1,
        boxShadow: "0 8px 28px rgba(0,0,0,0.22)",
      }}
    >
      <span style={{ color: "#E0A54A", fontSize: 16, fontWeight: 800, letterSpacing: 1.2 }}>
        TECHHANU
      </span>
      <span style={{ color: "rgba(244,241,234,0.72)" }}>|</span>
      <span>{copy}</span>
    </div>
  );
};
