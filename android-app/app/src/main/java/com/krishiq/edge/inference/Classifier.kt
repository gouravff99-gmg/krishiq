package com.krishiq.edge.inference

import ai.onnxruntime.OnnxTensor
import ai.onnxruntime.OrtEnvironment
import ai.onnxruntime.OrtException
import ai.onnxruntime.OrtSession
import java.nio.FloatBuffer

/** On-device inference. Not thread-safe: call from one background dispatcher. */
class Classifier private constructor(val bundle: ModelBundle, private val env: OrtEnvironment, private val session: OrtSession) : AutoCloseable {
    override fun close() = session.close()

    fun analyse(photo: Pixels): Analysis {
        val quality = ImageOps.quality(photo, bundle.quality)
        if (quality.issues.isNotEmpty()) return Analysis(Status.INVALID_IMAGE, issues = quality.issues)

        val size = bundle.inputSize.toLong()
        val started = System.nanoTime()
        val input = ImageOps.toTensor(photo, bundle.inputSize, bundle.mean, bundle.std)
        OnnxTensor.createTensor(env, FloatBuffer.wrap(input), longArrayOf(1, 3, size, size)).use { tensor ->
            session.run(mapOf("input" to tensor)).use { out ->
                fun floats(name: String) = (out[name].get() as OnnxTensor).floatBuffer.let { b -> FloatArray(b.remaining()).also(b::get) }
                val probs = floats("probs")
                val sugarcane = floats("sugarcane")[0].toDouble()
                val status = decide(probs, sugarcane, bundle)
                val order = probs.indices.sortedByDescending { probs[it] }
                val ms = (System.nanoTime() - started) / 1_000_000
                if (status == Status.UNSUPPORTED) return Analysis(status, sugarcane = sugarcane, inferenceMs = ms)
                val cams = floats("cams")
                val cell = cams.size / probs.size
                return Analysis(
                    status = status,
                    matches = order.take(3).map { Match(bundle.labels[it], probs[it].toDouble()) },
                    heatmap = normaliseHeatmap(cams.copyOfRange(order[0] * cell, (order[0] + 1) * cell)),
                    sugarcane = sugarcane,
                    inferenceMs = ms,
                )
            }
        }
    }

    companion object {
        fun load(open: (String) -> ByteArray): Classifier {
            try {
                val (bundle, model) = ModelBundle.load(open)
                val env = OrtEnvironment.getEnvironment()
                val session = OrtSession.SessionOptions().use { env.createSession(model, it) }
                val classes = (session.outputInfo["probs"]?.info as? ai.onnxruntime.TensorInfo)?.shape?.last()
                if (classes != bundle.labels.size.toLong()) {
                    session.close()
                    throw ModelException(ModelProblem.INCOMPATIBLE_VERSION)
                }
                return Classifier(bundle, env, session)
            } catch (e: OrtException) {
                throw ModelException(problemFor(e.code), e)
            } catch (e: OutOfMemoryError) {
                throw ModelException(ModelProblem.OUT_OF_MEMORY, e)
            } catch (e: LinkageError) { // native library missing for this phone's processor
                throw ModelException(ModelProblem.RUNTIME_FAILED, e)
            }
        }

        fun problemFor(code: OrtException.OrtErrorCode) = when (code) {
            OrtException.OrtErrorCode.ORT_NOT_IMPLEMENTED -> ModelProblem.UNSUPPORTED_OPERATORS
            OrtException.OrtErrorCode.ORT_INVALID_PROTOBUF,
            OrtException.OrtErrorCode.ORT_INVALID_GRAPH,
            OrtException.OrtErrorCode.ORT_NO_MODEL -> ModelProblem.INVALID_FILES
            else -> ModelProblem.RUNTIME_FAILED
        }
    }
}
