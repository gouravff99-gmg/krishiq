package com.krishiq.edge.inference

import kotlin.math.floor
import kotlin.math.max
import kotlin.math.min

/** Packed 0xRRGGBB pixels (alpha ignored), row by row. */
class Pixels(val argb: IntArray, val width: Int, val height: Int)

/**
 * Pure-Kotlin twins of the OpenCV calls used in training (ml/data_preprocessing, ml/uncertainty/quality.py).
 * ImageOpsTest compares them with values produced by the Python code.
 */
object ImageOps {
    private class Span(val from: Int, val weights: FloatArray)

    /** Which source pixels each target pixel covers, and by how much (cv2.INTER_AREA, shrinking only). */
    private fun spans(src: Int, dst: Int): Array<Span> {
        val scale = src.toDouble() / dst
        return Array(dst) { i ->
            val a = i * scale
            val b = min((i + 1) * scale, src.toDouble())
            val first = a.toInt()
            val last = min(src - 1, if (b > b.toInt() + 1e-9) b.toInt() else b.toInt() - 1)
            Span(first, FloatArray(last - first + 1) { k ->
                ((min(b, first + k + 1.0) - max(a, (first + k).toDouble())) / (b - a)).toFloat()
            })
        }
    }

    /** What cv2.INTER_AREA does instead as soon as one side has to grow: two neighbours per pixel, on both sides. */
    private fun neighbours(src: Int, dst: Int): Array<Span> {
        val scale = src.toDouble() / dst
        return Array(dst) { i ->
            val at = floor(i * scale).toInt()
            val f = (i + 1 - (at + 1) / scale).let { if (it <= 0) 0.0 else it - floor(it) }
            if (at >= src - 1) Span(src - 1, floatArrayOf(1f)) else Span(at, floatArrayOf((1 - f).toFloat(), f.toFloat()))
        }
    }

    fun resize(p: Pixels, width: Int, height: Int): Pixels {
        if (width == p.width && height == p.height) return p
        val grows = width > p.width || height > p.height
        val xs = if (grows) neighbours(p.width, width) else spans(p.width, width)
        val ys = if (grows) neighbours(p.height, height) else spans(p.height, height)
        val out = IntArray(width * height)
        val acc = FloatArray(width * 3)
        for (y in 0 until height) {
            acc.fill(0f)
            val rows = ys[y]
            for (r in rows.weights.indices) {
                val base = (rows.from + r) * p.width
                val wy = rows.weights[r]
                for (x in 0 until width) {
                    val cols = xs[x]
                    var red = 0f; var green = 0f; var blue = 0f
                    for (c in cols.weights.indices) {
                        val v = p.argb[base + cols.from + c]
                        val wx = cols.weights[c]
                        red += wx * (v shr 16 and 255); green += wx * (v shr 8 and 255); blue += wx * (v and 255)
                    }
                    acc[3 * x] += wy * red; acc[3 * x + 1] += wy * green; acc[3 * x + 2] += wy * blue
                }
            }
            for (x in 0 until width) {
                out[y * width + x] = (level(acc[3 * x]) shl 16) or (level(acc[3 * x + 1]) shl 8) or level(acc[3 * x + 2])
            }
        }
        return Pixels(out, width, height)
    }

    private fun level(v: Float) = (v + 0.5f).toInt().coerceIn(0, 255)

    /** Whole photo squashed to size x size, RGB, planar, (v / 255 - mean) / std. */
    fun toTensor(p: Pixels, size: Int, mean: FloatArray, std: FloatArray): FloatArray {
        val s = resize(p, size, size).argb
        val n = size * size
        val out = FloatArray(3 * n)
        for (i in 0 until n) for (c in 0..2) {
            out[c * n + i] = ((s[i] shr (16 - 8 * c) and 255) / 255f - mean[c]) / std[c]
        }
        return out
    }

    fun quality(p: Pixels, rules: QualityRules): QualityReport {
        val scale = 512.0 / max(p.width, p.height)
        val s = if (scale < 1) resize(p, max(1, (p.width * scale).toInt()), max(1, (p.height * scale).toInt())) else p
        val w = s.width
        val h = s.height
        val gray = IntArray(w * h) { i ->
            val v = s.argb[i]
            ((v shr 16 and 255) * 9798 + (v shr 8 and 255) * 19235 + (v and 255) * 3735 + 16384) shr 15
        }
        var sum = 0.0; var sumSq = 0.0; var total = 0L; var dark = 0; var bright = 0
        for (y in 0 until h) for (x in 0 until w) {
            val g = gray[y * w + x]
            total += g
            if (g < 8) dark++
            if (g > 247) bright++
            // borders mirror without repeating the edge pixel, like OpenCV's default
            val left = gray[y * w + if (x == 0) min(1, w - 1) else x - 1]
            val right = gray[y * w + if (x == w - 1) max(0, w - 2) else x + 1]
            val up = gray[(if (y == 0) min(1, h - 1) else y - 1) * w + x]
            val down = gray[(if (y == h - 1) max(0, h - 2) else y + 1) * w + x]
            val lap = (left + right + up + down - 4 * g).toDouble()
            sum += lap; sumSq += lap * lap
        }
        val n = (w * h).toDouble()
        val blur = sumSq / n - (sum / n) * (sum / n)
        val mean = total / n
        val issues = buildList {
            if (min(p.width, p.height) < rules.minSide) add(QualityIssue.TOO_SMALL)
            if (blur < rules.blurMin) add(QualityIssue.BLURRY)
            if (mean < rules.darkMean || dark / n > rules.clipFraction) add(QualityIssue.TOO_DARK)
            if (mean > rules.brightMean || bright / n > rules.clipFraction) add(QualityIssue.TOO_BRIGHT)
        }
        return QualityReport(issues, blur, mean)
    }
}

enum class QualityIssue { TOO_SMALL, BLURRY, TOO_DARK, TOO_BRIGHT, UNREADABLE }

data class QualityRules(val minSide: Int, val blurMin: Double, val darkMean: Double, val brightMean: Double, val clipFraction: Double)

data class QualityReport(val issues: List<QualityIssue>, val blur: Double, val brightness: Double)
