package com.virtualruler.app.data

import android.content.Context
import android.graphics.Bitmap
import com.virtualruler.app.domain.MeasureMode
import com.virtualruler.app.domain.Measurement
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.flow.Flow
import kotlinx.coroutines.flow.map
import kotlinx.coroutines.withContext
import java.io.File
import java.io.FileOutputStream

class MeasurementRepository(
    private val dao: MeasurementDao,
    private val context: Context
) {
    private fun dir(): File = File(context.filesDir, "measurements").apply { mkdirs() }

    val items: Flow<List<Measurement>> = dao.observeAll().map { list ->
        list.map {
            Measurement(it.id, it.createdAt, MeasureMode.from(it.mode), it.valueMeters, it.imagePath, it.note, it.pointsJson)
        }
    }

    suspend fun save(
        mode: MeasureMode,
        meters: Double,
        bitmap: Bitmap?,
        note: String,
        pointsJson: String?
    ): Measurement? = withContext(Dispatchers.IO) {
        var path: String? = null
        if (bitmap != null) {
            val f = File(dir(), "IMG_${System.currentTimeMillis()}.jpg")
            runCatching {
                FileOutputStream(f).use { bitmap.compress(Bitmap.CompressFormat.JPEG, 92, it) }
                path = f.absolutePath
            }
        }
        val e = MeasurementEntity(
            createdAt = System.currentTimeMillis(),
            mode = mode.key, valueMeters = meters, imagePath = path,
            note = note, pointsJson = pointsJson
        )
        val id = dao.insert(e)
        e.copy(id = id).let {
            Measurement(it.id, it.createdAt, mode, it.valueMeters, it.imagePath, it.note, it.pointsJson)
        }
    }

    /** Мягкое удаление: файлы остаются для Undo, чистятся при следующем запуске. */
    suspend fun delete(list: List<Measurement>) = withContext(Dispatchers.IO) {
        dao.deleteAll(list.map { it.toEntity() })
    }

    suspend fun restore(list: List<Measurement>) = withContext(Dispatchers.IO) {
        dao.insertAll(list.map { it.toEntity() })
    }

    suspend fun updateNote(m: Measurement, note: String) = withContext(Dispatchers.IO) {
        dao.update(m.toEntity().copy(note = note))
    }

    suspend fun cleanupOrphanFiles() = withContext(Dispatchers.IO) {
        val known = dao.getAll().mapNotNull { it.imagePath }.toSet()
        dir().listFiles()?.forEach { f -> if (f.absolutePath !in known) f.delete() }
    }

    private fun Measurement.toEntity() = MeasurementEntity(
        id = id, createdAt = createdAt, mode = mode.key,
        valueMeters = meters, imagePath = imagePath, note = note, pointsJson = pointsJson
    )
}
