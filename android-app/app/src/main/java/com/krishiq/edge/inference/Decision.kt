package com.krishiq.edge.inference

enum class Status { RELIABLE, UNCERTAIN, UNSUPPORTED, INVALID_IMAGE }

data class Match(val classId: String, val probability: Double)

class Analysis(
    val status: Status,
    /** Best matches first; empty unless the photo shows sugarcane. */
    val matches: List<Match> = emptyList(),
    val issues: List<QualityIssue> = emptyList(),
    /** Square heatmap (0..1, row by row) of the best match, or null when there is none to show. */
    val heatmap: FloatArray? = null,
    /** Probability from the separate sugarcane check. */
    val sugarcane: Double? = null,
    val inferenceMs: Long = 0,
)

/** Same order of checks as ml/inference/predictor.py: is it sugarcane, then calibrated confidence. */
fun decide(probs: FloatArray, sugarcane: Double, b: ModelBundle): Status {
    val best = probs.indices.maxBy { probs[it] }
    return when {
        !(sugarcane >= b.sugarcaneThreshold) -> // also refuses NaN
            Status.UNSUPPORTED
        probs[best] >= b.limits[best] -> Status.RELIABLE
        else -> Status.UNCERTAIN
    }
}

/** Grad-CAM post-processing: keep positive evidence, scale to 0..1. Null when there is no usable signal. */
fun normaliseHeatmap(raw: FloatArray): FloatArray? {
    if (raw.any { !it.isFinite() }) return null
    val pos = FloatArray(raw.size) { maxOf(raw[it], 0f) }
    val lo = pos.min()
    val range = pos.max() - lo
    return if (range < 1e-6f) null else FloatArray(pos.size) { (pos[it] - lo) / range }
}
