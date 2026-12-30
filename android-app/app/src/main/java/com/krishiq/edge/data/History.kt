package com.krishiq.edge.data

import android.content.Context
import android.graphics.Bitmap
import androidx.room.Dao
import androidx.room.Database
import androidx.room.Entity
import androidx.room.Insert
import androidx.room.PrimaryKey
import androidx.room.Query
import androidx.room.Room
import androidx.room.RoomDatabase
import com.krishiq.edge.inference.Analysis
import com.krishiq.edge.inference.Match
import com.krishiq.edge.inference.QualityIssue
import com.krishiq.edge.inference.Status
import kotlinx.coroutines.flow.Flow
import java.io.File
import java.io.IOException
import java.util.UUID

@Entity(tableName = "predictions")
data class PredictionRow(
    @PrimaryKey val id: String,
    val timestamp: Long,
    val status: String,
    /** Only set for reliable results, so an uncertain guess is never stored as a diagnosis. */
    val diseaseClass: String?,
    val confidence: Double?,
    /** "class:probability" pairs, best first. */
    val matches: String,
    val issues: String,
    /** Coarse heatmap values; stored instead of a second image. */
    val heatmap: String?,
    val modelVersion: String,
    /** File name inside filesDir/photos. */
    val photo: String,
) {
    fun toAnalysis() = Analysis(
        status = Status.valueOf(status),
        matches = split(matches).map { Match(it.substringBefore(':'), it.substringAfter(':').toDouble()) },
        issues = split(issues).map(QualityIssue::valueOf),
        heatmap = heatmap?.let { h -> split(h).map(String::toFloat).toFloatArray() },
    )

    companion object {
        private fun split(s: String) = s.split(',').filter { it.isNotEmpty() }

        fun of(id: String, timestamp: Long, a: Analysis, modelVersion: String) = PredictionRow(
            id = id,
            timestamp = timestamp,
            status = a.status.name,
            diseaseClass = a.matches.firstOrNull()?.classId.takeIf { a.status == Status.RELIABLE },
            confidence = a.matches.firstOrNull()?.probability,
            matches = a.matches.joinToString(",") { "${it.classId}:${it.probability}" },
            issues = a.issues.joinToString(",") { it.name },
            heatmap = a.heatmap?.joinToString(","),
            modelVersion = modelVersion,
            photo = "$id.jpg",
        )
    }
}

@Dao
interface PredictionDao {
    @Query("SELECT * FROM predictions ORDER BY timestamp DESC")
    fun all(): Flow<List<PredictionRow>>

    @Insert
    suspend fun insert(row: PredictionRow)

    @Query("DELETE FROM predictions WHERE id = :id")
    suspend fun delete(id: String)

    @Query("DELETE FROM predictions")
    suspend fun deleteAll()
}

@Database(entities = [PredictionRow::class], version = 1, exportSchema = false)
abstract class AppDatabase : RoomDatabase() {
    abstract fun predictions(): PredictionDao
}

class History(context: Context, private val dao: PredictionDao = open(context).predictions()) {
    private val photos = File(context.filesDir, "photos")
    val rows: Flow<List<PredictionRow>> = dao.all()

    /** Space used by saved photos, in bytes. */
    fun size() = photos.listFiles()?.sumOf(File::length) ?: 0L

    fun photoFile(row: PredictionRow) = File(photos, row.photo)

    /** Throws IOException when the phone is too full to keep the photo. */
    suspend fun save(analysis: Analysis, photo: Bitmap, modelVersion: String): PredictionRow {
        photos.mkdirs()
        if (photos.usableSpace < MIN_FREE_BYTES) throw IOException("storage low")
        val row = PredictionRow.of(UUID.randomUUID().toString(), System.currentTimeMillis(), analysis, modelVersion)
        val file = photoFile(row)
        try {
            file.outputStream().use { if (!photo.compress(Bitmap.CompressFormat.JPEG, 85, it)) throw IOException("encode failed") }
            dao.insert(row)
        } catch (e: Exception) {
            file.delete()
            throw e
        }
        return row
    }

    suspend fun delete(row: PredictionRow) {
        dao.delete(row.id)
        photoFile(row).delete()
    }

    suspend fun deleteAll() {
        dao.deleteAll()
        photos.deleteRecursively()
    }

    companion object {
        private const val MIN_FREE_BYTES = 20L * 1024 * 1024
        private fun open(context: Context) =
            Room.databaseBuilder(context, AppDatabase::class.java, "krishiq.db").build()
    }
}
