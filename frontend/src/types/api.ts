import { z } from "zod";

// Mirrors backend/app/schemas/prediction.py. Every response is parsed with these at the boundary.

export const ClassProbability = z.object({
  class_id: z.string(),
  display_name: z.string(),
  probability: z.number().min(0).max(1),
  summary: z.string(),
});

export const Heatmap = z
  .object({ rows: z.number().int().positive(), columns: z.number().int().positive(), values: z.array(z.number().min(0).max(1)) })
  .refine((h) => h.values.length === h.rows * h.columns);
export type Heatmap = z.infer<typeof Heatmap>;

export const PredictStatus = z.enum(["reliable", "uncertain", "unsupported", "invalid_image"]);

export const PredictResponse = z.object({
  status: PredictStatus,
  message: z.string(),
  predicted_class: ClassProbability.nullable(),
  calibrated_confidence: z.number().min(0).max(1).nullable(),
  alternatives: z.array(ClassProbability),
  uncertainty: z.object({
    confidence_threshold: z.number().nullable(),
    sugarcane_probability: z.number().nullable(),
    sugarcane_threshold: z.number().nullable(),
    quality_issues: z.array(z.string()),
  }),
  explanation: z.object({
    available: z.boolean(),
    gradcam_png_base64: z.string().nullable(),
    note: z.string(),
    // absent when the server is older than this page
    method: z.string().nullish(),
    heatmap: Heatmap.nullish(),
    warning: z.string().nullish(),
  }),
  guidance: z
    .object({
      title: z.string(),
      summary: z.string(),
      next_steps: z.array(z.string()),
      image_view: z.string(),
      confirmation: z.string().nullish(), // set when a photo can only raise a suspicion; `message` already contains it
    })
    .nullable(),
  model_version: z.string(),
  disclaimer: z.string(),
});

export const HealthResponse = z.object({
  status: z.enum(["ok", "degraded"]),
  model_loaded: z.boolean(),
  detail: z.string().nullable().optional(),
});

const SplitMetrics = z.object({
  n: z.number(),
  accuracy: z.number(),
  macro_precision: z.number(),
  macro_recall: z.number(),
  macro_f1: z.number(),
  ece_calibrated: z.number(),
  recall: z.record(z.string(), z.number()),
  labels_present: z.array(z.string()),
  confusion_matrix: z.array(z.array(z.number())),
  selective: z.object({ coverage: z.number(), accuracy_on_accepted: z.number().nullable() }),
});

export const ModelInfoResponse = z.object({
  architecture: z.string(),
  model_version: z.string(),
  supported_classes: z.array(z.object({ class_id: z.string(), display_name: z.string(), image_view: z.string() })),
  input_size: z.number(),
  temperature: z.number(),
  confidence_threshold: z.number(),
  sugarcane_threshold: z.number(),
  validation_status: z.object({
    metrics: z.record(z.string(), SplitMetrics),
    external_validated: z.boolean(),
    dataset_version: z.string().nullable().optional(),
  }),
  deployment: z.record(z.string(), z.unknown()),
  limitations: z.array(z.string()),
});

export type SplitMetrics = z.infer<typeof SplitMetrics>;
export type ClassProbability = z.infer<typeof ClassProbability>;
export type PredictStatus = z.infer<typeof PredictStatus>;
export type PredictResponse = z.infer<typeof PredictResponse>;
export type HealthResponse = z.infer<typeof HealthResponse>;
export type ModelInfoResponse = z.infer<typeof ModelInfoResponse>;
