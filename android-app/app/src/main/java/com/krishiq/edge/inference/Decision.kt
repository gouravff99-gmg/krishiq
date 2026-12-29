package com.krishiq.edge.inference

enum class Status { RELIABLE, UNCERTAIN, UNSUPPORTED, INVALID_IMAGE }

data class Match(val classId: String, val probability: Double)

class Analysis(
    val status: Status,
    /** Best matches first; empty unless the photo was inside the model's scope. */
    val matches: List<Match> = emptyList(),
    val issues: List<QualityIssue> = emptyList(),
    /** Square heatmap (0..1, row by row) of the best match, or null when there is none to show. */
    val heatmap: FloatArray? = null,
    val oodScore: Double? = null,
    val inferenceMs: Long = 0,
)

/** Same order of checks as ml/inference/predictor.py: scope first, then calibrated confidence. */
fun decide(probs: FloatArray, oodScore: Double, b: ModelBundle): Status = when {
    !oodScore.isFinite() || oodScore > b.oodThreshold -> Status.UNSUPPORTED
    probs.max() >= b.confidenceThreshold -> Status.RELIABLE
    else -> Status.UNCERTAIN
}

/** Grad-CAM post-processing: keep positive evidence, scale to 0..1. Null when there is no usable signal. */
fun normaliseHeatmap(raw: FloatArray): FloatArray? {
    if (raw.any { !it.isFinite() }) return null
    val pos = FloatArray(raw.size) { maxOf(raw[it], 0f) }
    val lo = pos.min()
    val range = pos.max() - lo
    return if (range < 1e-6f) null else FloatArray(pos.size) { (pos[it] - lo) / range }
}
