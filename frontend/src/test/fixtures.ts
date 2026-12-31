import type { ModelInfoResponse, PredictResponse } from "../types/api";

// Test fixtures only (shape of real API responses) - never imported by app code.
const base = {
  uncertainty: { confidence_threshold: 0.8, sugarcane_probability: 0.99, sugarcane_threshold: 0.5, quality_issues: [] },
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
  predicted_class: { class_id: "red_rot", display_name: "Red rot", probability: 0.95, summary: "Red midrib" },
  calibrated_confidence: 0.95,
  alternatives: [{ class_id: "healthy", display_name: "Healthy leaf", probability: 0.03, summary: "Green" }],
  explanation: { available: true, gradcam_png_base64: "iVBORw0KGgo=", note: "supporting evidence" },
  guidance: { title: "Red rot", summary: "s", next_steps: ["Split a suspect stalk"], image_view: "Leaf midrib" },
};

export const uncertain: PredictResponse = {
  ...base,
  status: "uncertain",
  message: "The model cannot reliably tell which condition this is.",
  calibrated_confidence: 0.55,
  predicted_class: { class_id: "red_rot", display_name: "Red rot", probability: 0.55, summary: "Red midrib" },
  alternatives: [{ class_id: "brown_spot", display_name: "Brown spot", probability: 0.3, summary: "Oval spots" }],
};

export const invalid: PredictResponse = {
  ...base,
  status: "invalid_image",
  message: "The image cannot be analysed reliably.",
  uncertainty: { ...base.uncertainty, quality_issues: ["Image is too blurry."] },
};

const split = {
  n: 40, accuracy: 0.9, macro_precision: 0.88, macro_recall: 0.87, macro_f1: 0.86, ece_calibrated: 0.03,
  recall: { red_rot: 0.75, healthy: 1 }, labels_present: ["healthy", "red_rot"], confusion_matrix: [[20, 0], [5, 15]],
  selective: { coverage: 0.7, accuracy_on_accepted: 0.98 },
};

export const modelInfo: ModelInfoResponse = {
  architecture: "convnext", model_version: "convnext-test", input_size: 224, temperature: 1.2, confidence_threshold: 0.8, sugarcane_threshold: 0.5,
  supported_classes: [
    { class_id: "healthy", display_name: "Healthy leaf", image_view: "Leaf" },
    { class_id: "red_rot", display_name: "Red rot", image_view: "Leaf midrib" },
  ],
  validation_status: { metrics: { train: { ...split, n: 6837 }, test: split, external: { ...split, n: 12, accuracy: 0.61 } }, external_validated: true, dataset_version: "v" },
  deployment: {}, limitations: [],
};
