package com.krishiq.edge

import android.content.pm.PackageManager
import android.graphics.Bitmap
import android.graphics.BitmapFactory
import android.media.ExifInterface
import android.net.Uri
import android.os.Debug
import android.os.Bundle
import androidx.lifecycle.ViewModelProvider
import androidx.room.Room
import androidx.test.core.app.ActivityScenario
import androidx.test.ext.junit.runners.AndroidJUnit4
import androidx.test.platform.app.InstrumentationRegistry
import com.krishiq.edge.data.AppDatabase
import com.krishiq.edge.data.History
import com.krishiq.edge.data.loadDiseases
import com.krishiq.edge.data.openPhoto
import com.krishiq.edge.data.toPixels
import com.krishiq.edge.inference.Classifier
import com.krishiq.edge.inference.Status
import kotlinx.coroutines.flow.first
import kotlinx.coroutines.runBlocking
import org.json.JSONArray
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNotNull
import org.junit.Assert.assertNull
import org.junit.Assert.assertSame
import org.junit.Assert.assertThrows
import org.junit.Assert.assertTrue
import org.junit.Test
import org.junit.runner.RunWith
import java.io.File
import java.io.IOException

/** Runs the real trained model on real, held-out photos. Expected answers come from make_android_fixtures.py --photos. */
@RunWith(AndroidJUnit4::class)
class DeviceTest {
    private val instrumentation = InstrumentationRegistry.getInstrumentation()
    private val app = instrumentation.targetContext
    private val testAssets = instrumentation.context.assets
    private val classifier get() = (app.applicationContext as KrishiqApp).classifier()

    private fun file(name: String, bytes: ByteArray) = File(app.cacheDir, name).apply { writeBytes(bytes) }
    private fun photo(name: String) = file(name, testAssets.open("photos/$name").use { it.readBytes() })
    private fun open(f: File) = openPhoto(app.contentResolver, Uri.fromFile(f))
    private val expected by lazy { JSONArray(testAssets.open("photos/expected.json").use { it.readBytes().decodeToString() }) }

    private fun report(text: String) = instrumentation.sendStatus(0, Bundle().apply { putString("stream", "\n$text") })

    @Test fun realPhotosGetTheSameAnswerAsPython() {
        val wrong = mutableListOf<String>()
        for (i in 0 until expected.length()) {
            val e = expected.getJSONObject(i)
            val a = classifier.analyse(open(photo(e.getString("file"))).toPixels())
            val top = e.getJSONArray("matches")
            val sameTop = a.matches.isEmpty() || a.matches[0].classId == top.getJSONArray(0).getString(0) &&
                kotlin.math.abs(a.matches[0].probability - top.getJSONArray(0).getDouble(1)) < 0.05
            if (a.status.name != e.getString("status") || !sameTop) {
                wrong += "${e.getString("label")}: phone ${a.status} ${a.matches.firstOrNull()} sugarcane ${a.sugarcane}, python $e"
            }
        }
        report("parity: ${expected.length() - wrong.size}/${expected.length()} photos identical")
        assertTrue(wrong.joinToString("\n"), wrong.isEmpty())
    }

    @Test fun reopeningTheAppDoesNotLoadASecondModel() {
        fun openedModel(): Classifier = ActivityScenario.launch(MainActivity::class.java).use { screen ->
            lateinit var vm: AppViewModel
            screen.onActivity { vm = ViewModelProvider(it)[AppViewModel::class.java] }
            val end = System.currentTimeMillis() + 30_000
            while (vm.model !is ModelState.Ready && System.currentTimeMillis() < end) Thread.sleep(50)
            (vm.model as ModelState.Ready).classifier
        }
        assertSame(openedModel(), openedModel())
    }

    @Test fun largeCameraPhotoIsHandled() {
        val e = (0 until expected.length()).map(expected::getJSONObject).first { it.getString("status") == "RELIABLE" }
        val small = open(photo(e.getString("file")))
        val big = File(app.cacheDir, "big.jpg")
        Bitmap.createScaledBitmap(small, 3000, 4000, true).let { b -> big.outputStream().use { b.compress(Bitmap.CompressFormat.JPEG, 92, it) } }
        val opened = open(big)
        assertTrue("${opened.width}x${opened.height}", maxOf(opened.width, opened.height) in 1000..2047)
        assertEquals(e.getJSONArray("matches").getJSONArray(0).getString(0), classifier.analyse(opened.toPixels()).matches.first().classId)
    }

    @Test fun rotationTagIsApplied() {
        val f = photo(expected.getJSONObject(0).getString("file"))
        val raw = BitmapFactory.decodeFile(f.path)
        ExifInterface(f.path).apply { setAttribute(ExifInterface.TAG_ORIENTATION, "${ExifInterface.ORIENTATION_ROTATE_90}"); saveAttributes() }
        val upright = open(f)
        assertEquals(raw.width to raw.height, upright.height to upright.width)
    }

    @Test fun damagedAndForeignFilesAreRefused() {
        val good = photo(expected.getJSONObject(0).getString("file")).readBytes()
        assertThrows(IOException::class.java) { open(file("cut.jpg", good.copyOf(300))) }
        assertThrows(IOException::class.java) { open(file("text.jpg", "not a photo".toByteArray())) }
        assertThrows(IOException::class.java) { open(file("empty.jpg", ByteArray(0))) }
    }

    @Test fun blackPhotoIsInvalidNotADiagnosis() {
        val a = classifier.analyse(Bitmap.createBitmap(800, 600, Bitmap.Config.ARGB_8888).toPixels())
        assertEquals(Status.INVALID_IMAGE, a.status)
        assertTrue(a.matches.isEmpty())
    }

    @Test fun historySurvivesReopeningAndDeletesEverything() = runBlocking {
        val name = "test-history.db"
        app.deleteDatabase(name)
        val savedPhotos = File(app.filesDir, "photos")
        val before = savedPhotos.list()?.size ?: 0
        val bitmap = open(photo(expected.getJSONObject(0).getString("file")))
        val analysis = classifier.analyse(bitmap.toPixels())
        val db1 = Room.databaseBuilder(app, AppDatabase::class.java, name).build()
        val row = History(app, db1.predictions()).save(analysis, bitmap, "test")
        db1.close()

        val db2 = Room.databaseBuilder(app, AppDatabase::class.java, name).build()
        val history = History(app, db2.predictions())
        val back = history.rows.first().single()
        assertEquals(row, back)
        assertEquals(analysis.matches, back.toAnalysis().matches)
        assertEquals(analysis.heatmap?.toList(), back.toAnalysis().heatmap?.toList())
        assertTrue(history.photoFile(back).length() > 0)
        if (analysis.status != Status.RELIABLE) assertNull(back.diseaseClass)
        history.delete(back)
        assertTrue(history.rows.first().isEmpty())
        assertEquals(before, savedPhotos.list()?.size ?: 0)
        db2.close()
        app.deleteDatabase(name)
        Unit
    }

    @Test fun appCannotUseTheInternet() {
        val asked = app.packageManager.getPackageInfo(app.packageName, PackageManager.GET_PERMISSIONS).requestedPermissions.orEmpty()
        assertFalse(asked.joinToString(), asked.any { it.contains("INTERNET") || it.contains("LOCATION") || it.contains("STORAGE") || it.contains("MEDIA") })
        assertThrows(Exception::class.java) { java.net.Socket().use { it.connect(java.net.InetSocketAddress("8.8.8.8", 53), 2000) } }
    }

    @Test fun everyClassHasGuidance() {
        val d = loadDiseases(app)
        classifier.bundle.labels.forEach { assertNotNull(it, d[it]); assertTrue(d.getValue(it).steps.isNotEmpty()) }
    }

    @Test fun benchmark() {
        val t0 = System.nanoTime()
        val c = Classifier.load { n -> app.assets.open(n).use { it.readBytes() } }
        val loadMs = (System.nanoTime() - t0) / 1_000_000
        val e = (0 until expected.length()).map(expected::getJSONObject).first { it.getString("status") == "RELIABLE" }
        val px = open(photo(e.getString("file"))).toPixels()
        val whole = LongArray(60)
        val model = LongArray(60) { i ->
            val t = System.nanoTime()
            val a = c.analyse(px)
            whole[i] = (System.nanoTime() - t) / 1_000_000
            a.inferenceMs
        }
        whole.sort(); model.sort()
        c.close()
        classifier.analyse(px) // so that the memory below is that of the app: one loaded model
        val mem = Debug.MemoryInfo().also(Debug::getMemoryInfo).totalPss / 1024
        report("benchmark on ${android.os.Build.MODEL} (${android.os.Build.SUPPORTED_ABIS[0]}, Android ${android.os.Build.VERSION.RELEASE}): " +
            "load $loadMs ms; resize+model median ${model[30]} ms, p95 ${model[57]} ms; with quality check median ${whole[30]} ms; app memory $mem MB")
    }
}
