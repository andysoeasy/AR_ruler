package com.virtualruler.app.ui.screens.photo

import android.graphics.Bitmap
import android.graphics.Canvas
import android.graphics.PointF
import androidx.compose.runtime.*
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.ImageBitmap
import androidx.compose.ui.graphics.asImageBitmap
import androidx.compose.ui.graphics.toArgb
import androidx.compose.ui.unit.IntSize
import com.virtualruler.app.domain.MeasureMath
import com.virtualruler.app.util.ImageUtils

enum class PhotoTool(val label: String) { BRUSH("Кисть"), ERASER("Ластик"), REF("Эталон"), MEASURE("Объект") }

data class Stroke(val points: List<PointF>, val color: Int, val widthRel: Float, val erase: Boolean)

val BrushPalette = listOf(
    Color(0xFFC6FF3E), Color(0xFFFFB300), Color(0xFF29D3E8),
    Color(0xFFFF3D81), Color(0xFFFFFFFF), Color(0xFF3DDC84)
)

/** Состояние редактора фото. Всё хранится в пикселях исходного изображения. */
class PhotoEditorState(val bitmap: Bitmap) {
    val image: ImageBitmap = bitmap.asImageBitmap()
    val imgW = bitmap.width
    val imgH = bitmap.height
    private val minDim = minOf(imgW, imgH).toFloat()

    var viewSize by mutableStateOf(IntSize.Zero)
    var zoom by mutableStateOf(1f)
    var offset by mutableStateOf(Offset.Zero)

    var tool by mutableStateOf(PhotoTool.REF)
    var brushColor by mutableStateOf(BrushPalette[0])
    var brushWidth by mutableStateOf(0.012f)
    var paletteOpen by mutableStateOf(false)

    val strokes = mutableStateListOf<Stroke>()
    private val redoStack = ArrayList<Stroke>()
    var overlayRevision by mutableIntStateOf(0); private set
    var overlayImage by mutableStateOf<ImageBitmap?>(null); private set
    private var overlayBitmap: Bitmap? = null

    var liveStroke by mutableStateOf<List<PointF>?>(null)
    var liveRevision by mutableIntStateOf(0)

    var refPoints by mutableStateOf<List<PointF>>(emptyList())
    var objPoints by mutableStateOf<List<PointF>>(emptyList())
    var refMeters by mutableStateOf<Double?>(null)
    var showRefDialog by mutableStateOf(false)

    var maskBitmap by mutableStateOf<Bitmap?>(null)
    var maskImage by mutableStateOf<ImageBitmap?>(null)

    val fitScale: Float
        get() = if (viewSize.width == 0 || viewSize.height == 0) 1f
        else minOf(viewSize.width.toFloat() / imgW, viewSize.height.toFloat() / imgH)
    val scale: Float get() = fitScale * zoom

    fun screenToImage(p: Offset): Offset {
        val cx = viewSize.width / 2f; val cy = viewSize.height / 2f
        val x = (p.x - cx - offset.x) / scale + imgW / 2f
        val y = (p.y - cy - offset.y) / scale + imgH / 2f
        return Offset(x.coerceIn(0f, imgW.toFloat()), y.coerceIn(0f, imgH.toFloat()))
    }

    fun imageToScreen(p: PointF): Offset {
        val cx = viewSize.width / 2f; val cy = viewSize.height / 2f
        return Offset(
            cx + offset.x + (p.x - imgW / 2f) * scale,
            cy + offset.y + (p.y - imgH / 2f) * scale
        )
    }

    fun applyTransform(zoomChange: Float, pan: Offset, centroid: Offset) {
        val newZoom = (zoom * zoomChange).coerceIn(0.5f, 8f)
        val k = newZoom / zoom
        val c = Offset(viewSize.width / 2f, viewSize.height / 2f)
        offset = (centroid - c) * (1f - k) + offset * k + pan
        zoom = newZoom
    }

    fun pan(delta: Offset) { offset += delta }
    fun resetView() { zoom = 1f; offset = Offset.Zero }

    fun commitLive(points: List<PointF>, erase: Boolean) {
        if (points.isEmpty()) return
        strokes.add(Stroke(points.toList(), brushColor.toArgb(), brushWidth, erase))
        redoStack.clear()
        rerenderOverlay()
    }

    fun undo() {
        if (strokes.isEmpty()) return
        redoStack.add(strokes.removeAt(strokes.lastIndex))
        rerenderOverlay()
    }

    fun redo() {
        if (redoStack.isEmpty()) return
        strokes.add(redoStack.removeAt(redoStack.lastIndex))
        rerenderOverlay()
    }

    fun clearStrokes() {
        strokes.clear(); redoStack.clear()
        maskBitmap = null; maskImage = null
        rerenderOverlay()
    }

    fun setMask(mask: Bitmap) {
        val scaled = Bitmap.createScaledBitmap(mask, imgW, imgH, true)
        val px = IntArray(imgW * imgH)
        scaled.getPixels(px, 0, imgW, 0, 0, imgW, imgH)
        for (i in px.indices) {
            val c = px[i]
            val lum = ((c shr 16 and 0xFF) + (c shr 8 and 0xFF) + (c and 0xFF)) / 3
            px[i] = (lum.coerceIn(0, 200) shl 24) or 0x00C6FF3E
        }
        val out = Bitmap.createBitmap(imgW, imgH, Bitmap.Config.ARGB_8888)
        out.setPixels(px, 0, imgW, 0, 0, imgW, imgH)
        maskBitmap = out
        maskImage = out.asImageBitmap()
    }

    private fun rerenderOverlay() {
        val bmp = overlayBitmap
            ?: Bitmap.createBitmap(imgW, imgH, Bitmap.Config.ARGB_8888).also { overlayBitmap = it }
        bmp.eraseColor(0)
        val c = Canvas(bmp)
        for (s in strokes) ImageUtils.drawStroke(c, s, minDim)
        overlayImage = bmp.asImageBitmap()
        overlayRevision++
    }

    fun placeRef(p: PointF) {
        refPoints = if (refPoints.size >= 2) listOf(p) else refPoints + p
        if (refPoints.size == 2) showRefDialog = true
    }

    fun placeObj(p: PointF) {
        objPoints = if (objPoints.size >= 2) listOf(p) else objPoints + p
    }

    val refPx: Float?
        get() = refPoints.takeIf { it.size == 2 }
            ?.let { MeasureMath.distancePx(Offset(it[0].x, it[0].y), Offset(it[1].x, it[1].y)) }
    val objPx: Float?
        get() = objPoints.takeIf { it.size == 2 }
            ?.let { MeasureMath.distancePx(Offset(it[0].x, it[0].y), Offset(it[1].x, it[1].y)) }
    val resultMeters: Double?
        get() {
            val r = refPx; val o = objPx; val m = refMeters ?: return null
            if (r == null || o == null || r < 1f) return null
            return MeasureMath.photoMeters(m, r, o)
        }

    val hasMarkup: Boolean
        get() = strokes.isNotEmpty() || refPoints.isNotEmpty() || objPoints.isNotEmpty() || maskBitmap != null
}
