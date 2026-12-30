package com.krishiq.edge

import ai.onnxruntime.OrtException.OrtErrorCode
import com.krishiq.edge.inference.Classifier
import com.krishiq.edge.inference.ImageOps
import com.krishiq.edge.inference.ModelBundle
import com.krishiq.edge.inference.ModelException
import com.krishiq.edge.inference.ModelProblem
import com.krishiq.edge.inference.Pixels
import com.krishiq.edge.inference.QualityIssue
import com.krishiq.edge.inference.QualityRules
import com.krishiq.edge.inference.Status
import com.krishiq.edge.inference.decide
import com.krishiq.edge.inference.normaliseHeatmap
import org.json.JSONArray
import org.junit.Assert.assertArrayEquals
import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Assert.assertThrows
import org.junit.Assert.assertTrue
import org.junit.Test
import java.io.FileNotFoundException
import java.security.MessageDigest

class EngineTest {
    private val mean = floatArrayOf(0.485f, 0.456f, 0.406f)
    private val std = floatArrayOf(0.229f, 0.224f, 0.225f)
    private val rules = QualityRules(224, 6.0, 25.0, 235.0, 0.5)

    @Test fun preprocessingMatchesPython() {
        val cases = JSONArray(javaClass.getResource("/preprocessing.json")!!.readText())
        for (i in 0 until cases.length()) {
            val c = cases.getJSONObject(i)
            val px = c.getJSONArray("pixels")
            val p = Pixels(IntArray(px.length(), px::getInt), c.getInt("width"), c.getInt("height"))
            val got = ImageOps.toTensor(p, c.getInt("size"), mean, std)
            val want = c.getJSONArray("tensor")
            // one 8-bit step (rounding ties) is 1 / 255 / 0.224 = 0.0176
            for (k in 0 until want.length()) assertEquals("case $i value $k", want.getDouble(k), got[k * c.getInt("step")].toDouble(), 0.0181)
            val q = ImageOps.quality(p, rules)
            assertEquals(c.getDouble("blur"), q.blur, c.getDouble("blur") * 0.01)
            assertEquals(c.getDouble("brightness"), q.brightness, 0.1)
        }
    }

    @Test fun badPhotosAreNamed() {
        fun flat(level: Int, w: Int = 300, h: Int = 300) = ImageOps.quality(Pixels(IntArray(w * h) { level * 0x010101 }, w, h), rules).issues
        assertEquals(listOf(QualityIssue.BLURRY), flat(120))
        assertEquals(listOf(QualityIssue.BLURRY, QualityIssue.TOO_DARK), flat(3))
        assertEquals(listOf(QualityIssue.BLURRY, QualityIssue.TOO_BRIGHT), flat(255))
        assertTrue(QualityIssue.TOO_SMALL in flat(120, 100, 300))
        assertTrue(QualityIssue.TOO_SMALL in flat(120, 1, 1))
    }

    private fun files(schema: Int = ModelBundle.SCHEMA, limits: String = ""): MutableMap<String, ByteArray> {
        val m = mutableMapOf(
            "bundle.json" to """{"schema_version":$schema,"model_version":"t","architecture":"a","dataset_version":"d","operating_point":{"confidence_threshold":0.8,"sugarcane_threshold":0.5$limits}}""",
            "labels.json" to """{"labels":["x","y"]}""",
            "preprocessing.json" to """{"input_size":224,"mean":[0,0,0],"std":[1,1,1],"quality":{"min_side":224,"blur_min":6,"dark_max_mean":25,"bright_min_mean":235,"clip_fraction":0.5}}""",
            "metrics.json" to "{}", "model.onnx" to "weights",
        ).mapValues { it.value.toByteArray() }.toMutableMap()
        m["checksums.txt"] = m.entries.joinToString("\n") { (k, v) ->
            MessageDigest.getInstance("SHA-256").digest(v).joinToString("") { "%02x".format(it) } + "  " + k
        }.toByteArray()
        return m
    }

    private fun load(f: Map<String, ByteArray>) = ModelBundle.load { f[it] ?: throw FileNotFoundException(it) }.first

    private fun problem(f: Map<String, ByteArray>) = assertThrows(ModelException::class.java) { load(f) }.problem

    @Test fun modelProblemsAreToldApart() {
        assertEquals(listOf("x", "y"), load(files()).labels)
        assertEquals(ModelProblem.MISSING_FILES, problem(files() - "model.onnx"))
        assertEquals(ModelProblem.INVALID_FILES, problem(files() + ("model.onnx" to "tampered".toByteArray())))
        assertEquals(ModelProblem.INCOMPATIBLE_VERSION, problem(files(schema = 99)))
        assertEquals(ModelProblem.UNSUPPORTED_OPERATORS, Classifier.problemFor(OrtErrorCode.ORT_NOT_IMPLEMENTED))
        assertEquals(ModelProblem.INVALID_FILES, Classifier.problemFor(OrtErrorCode.ORT_INVALID_PROTOBUF))
        assertEquals(ModelProblem.RUNTIME_FAILED, Classifier.problemFor(OrtErrorCode.ORT_FAIL))
    }

    @Test fun highConfidenceNeverOverridesTheSugarcaneCheck() {
        val b = load(files())
        assertEquals(Status.UNSUPPORTED, decide(floatArrayOf(0.99f, 0.01f), 0.4, b))
        assertEquals(Status.UNSUPPORTED, decide(floatArrayOf(0.99f, 0.01f), Double.NaN, b))
        assertEquals(Status.RELIABLE, decide(floatArrayOf(0.9f, 0.1f), 0.5, b))
        assertEquals(Status.UNCERTAIN, decide(floatArrayOf(0.7f, 0.3f), 0.51, b))
    }

    @Test fun eachDiseaseHasItsOwnLimit() {
        val b = load(files(limits = ""","class_limits":[1.01,0.6]"""))
        assertEquals(Status.UNCERTAIN, decide(floatArrayOf(1f, 0f), 0.9, b)) // seen on one farm only: never reliable
        assertEquals(Status.RELIABLE, decide(floatArrayOf(0.35f, 0.65f), 0.9, b))
        assertEquals(1.01, b.limitFor("x"), 0.0)
        assertEquals(ModelProblem.INVALID_FILES, problem(files(limits = ""","class_limits":[0.6]""")))
        assertEquals(listOf(0.8, 0.8), load(files()).limits) // models exported earlier have one limit for all
    }

    @Test fun heatmapKeepsOnlyPositiveEvidence() {
        assertArrayEquals(floatArrayOf(0f, 0.5f, 1f, 0f), normaliseHeatmap(floatArrayOf(-4f, 1f, 2f, 0f)), 1e-6f)
        assertNull(normaliseHeatmap(floatArrayOf(-1f, -2f)))
        assertNull(normaliseHeatmap(floatArrayOf(1f, Float.NaN)))
    }
}
