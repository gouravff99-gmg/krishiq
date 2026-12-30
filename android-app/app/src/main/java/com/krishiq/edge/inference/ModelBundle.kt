package com.krishiq.edge.inference

import org.json.JSONArray
import org.json.JSONObject
import java.io.FileNotFoundException
import java.io.IOException
import java.security.MessageDigest

/** Why the model cannot be used. Each value has its own message in strings.xml. */
enum class ModelProblem { MISSING_FILES, INVALID_FILES, UNSUPPORTED_OPERATORS, INCOMPATIBLE_VERSION, OUT_OF_MEMORY, RUNTIME_FAILED }

class ModelException(val problem: ModelProblem, cause: Throwable? = null) : Exception(problem.name, cause)

/** Everything exported next to model.onnx by scripts/deployment/export_edge.py. */
class ModelBundle(
    val modelVersion: String,
    val architecture: String,
    val datasetVersion: String,
    val evaluatedOn: String?,
    val labels: List<String>,
    val inputSize: Int,
    val mean: FloatArray,
    val std: FloatArray,
    /** Probability each label needs for a reliable result, in the order of [labels]. Above 1: never reliable, seen on one farm only. */
    val limits: List<Double>,
    val sugarcaneThreshold: Double,
    val quality: QualityRules,
    val metrics: JSONObject,
) {
    fun limitFor(classId: String) = limits[labels.indexOf(classId)]

    companion object {
        const val SCHEMA = 2
        private val JSON_FILES = listOf("bundle.json", "labels.json", "preprocessing.json", "metrics.json")

        /** Reads and verifies the bundle; [open] returns a file's bytes or throws FileNotFoundException. */
        fun load(open: (String) -> ByteArray): Pair<ModelBundle, ByteArray> {
            val files = try {
                (JSON_FILES + "model.onnx" + "checksums.txt").associateWith(open)
            } catch (e: FileNotFoundException) {
                throw ModelException(ModelProblem.MISSING_FILES, e)
            } catch (e: IOException) {
                throw ModelException(ModelProblem.INVALID_FILES, e)
            }
            val sums = files.getValue("checksums.txt").decodeToString().lines().filter { it.isNotBlank() }
                .associate { line -> line.substringAfter("  ").trim() to line.substringBefore("  ") }
            for (name in JSON_FILES + "model.onnx") {
                if (sums[name] != sha256(files.getValue(name))) throw ModelException(ModelProblem.INVALID_FILES)
            }
            return try {
                parse { JSONObject(files.getValue(it).decodeToString()) } to files.getValue("model.onnx")
            } catch (e: org.json.JSONException) {
                throw ModelException(ModelProblem.INVALID_FILES, e)
            }
        }

        private fun parse(json: (String) -> JSONObject): ModelBundle {
            val b = json("bundle.json")
            if (b.getInt("schema_version") != SCHEMA) throw ModelException(ModelProblem.INCOMPATIBLE_VERSION)
            val pre = json("preprocessing.json")
            val q = pre.getJSONObject("quality")
            val point = b.getJSONObject("operating_point")
            val labels = json("labels.json").getJSONArray("labels").let { a -> List(a.length(), a::getString) }
            // models exported before 31 December 2026 have one limit for all
            val limits = point.optJSONArray("class_limits")?.let { a -> List(a.length(), a::getDouble) }
                ?: point.getDouble("confidence_threshold").let { one -> labels.map { one } }
            if (limits.size != labels.size) throw ModelException(ModelProblem.INVALID_FILES)
            return ModelBundle(
                modelVersion = b.getString("model_version"),
                architecture = b.getString("architecture"),
                datasetVersion = b.getString("dataset_version"),
                evaluatedOn = b.optString("evaluated_on").ifEmpty { null },
                labels = labels,
                inputSize = pre.getInt("input_size"),
                mean = pre.getJSONArray("mean").floats(),
                std = pre.getJSONArray("std").floats(),
                limits = limits,
                sugarcaneThreshold = point.getDouble("sugarcane_threshold"),
                quality = QualityRules(q.getInt("min_side"), q.getDouble("blur_min"), q.getDouble("dark_max_mean"),
                    q.getDouble("bright_min_mean"), q.getDouble("clip_fraction")),
                metrics = json("metrics.json"),
            )
        }

        private fun JSONArray.floats() = FloatArray(length()) { getDouble(it).toFloat() }

        private fun sha256(bytes: ByteArray) =
            MessageDigest.getInstance("SHA-256").digest(bytes).joinToString("") { "%02x".format(it) }
    }
}
