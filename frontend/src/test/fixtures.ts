import type { PredictResponse } from "../types/api";

// Test fixtures only (shape of real API responses) - never imported by app code.
const base = {
  uncertainty: { confidence_threshold: 0.8, ood_score: 10, ood_threshold: 40, quality_issues: [] },
  explanation: { available: false, gradcam_png_base64: null, note: "n/a" },
  guidance: null,
  model_version: "convnext-test",
  disclaimer: "Decision support only.",
  predicted_class: null,
  calibrated_confidence: null,
  alternatives: [],
} satisfies Partial<PredictResponse>;

export const reliable: PredictResponse = {
  ...base,
  status: "reliable",
  message: "ok",
  predicted_class: { class_id: "red_rot", display_name: "Red rot", probability: 0.95 },
  calibrated_confidence: 0.95,
  alternatives: [{ class_id: "healthy", display_name: "Healthy leaf", probability: 0.03 }],
  explanation: { available: true, gradcam_png_base64: "iVBORw0KGgo=", note: "supporting evidence" },
  guidance: { title: "Red rot", summary: "s", next_steps: ["Split a suspect stalk"], image_view: "Leaf midrib" },
};

export const uncertain: PredictResponse = {
  ...base,
  status: "uncertain",
  message: "The model cannot reliably tell which condition this is.",
  calibrated_confidence: 0.55,
  alternatives: [
    { class_id: "red_rot", display_name: "Red rot", probability: 0.55 },
    { class_id: "brown_spot", display_name: "Brown spot", probability: 0.3 },
  ],
};

export const invalid: PredictResponse = {
  ...base,
  status: "invalid_image",
  message: "The image cannot be analysed reliably.",
  uncertainty: { ...base.uncertainty, quality_issues: ["Image is too blurry."] },
};
