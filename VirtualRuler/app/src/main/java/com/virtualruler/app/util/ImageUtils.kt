package com.virtualruler.app.util

import android.content.Context
import android.content.Intent
import android.graphics.*
import android.net.Uri
import androidx.core.content.FileProvider
import androidx.exifinterface.media.ExifInterface
import com.virtualruler.app.ui.screens.photo.Stroke
import java.io.File
import java.io.FileOutputStream

object ImageUtils {

    fun decode(context: Context, uri: Uri, maxDim: Int = 2048): Bitmap? {
        return runCatching {
            val bounds = BitmapFactory.Options().apply { inJustDecodeBounds = true }
            context.contentResolver.openInputStream(uri)?.use {
                BitmapFactory.decodeStream(it, null, bounds)
            }
            var sample = 1
            while (bounds.outWidth / sample > maxDim || bounds.outHeight / sample > maxDim) sample *= 2
            val opts = BitmapFactory.Options().apply { inSampleSize = sample }
            var bmp = context.contentResolver.openInputStream(uri)?.use {
                BitmapFactory.decodeStream(it, null, opts)
            } ?: return null
            val exif = context.contentResolver.openInputStream(uri)?.use { ExifInterface(it) }
            val degrees = when (exif?.getAttributeInt(ExifInterface.TAG_ORIENTATION, ExifInterface.ORIENTATION_NORMAL)) {
                ExifInterface.ORIENTATION_ROTATE_90 -> 90f
                ExifInterface.ORIENTATION_ROTATE_180 -> 180f
                ExifInterface.ORIENTATION_ROTATE_270 -> 270f
                else -> 0f
            }
            if (degrees != 0f) {
                val m = Matrix().apply { postRotate(degrees) }
                val rotated = Bitmap.createBitmap(bmp, 0, 0, bmp.width, bmp.height, m, true)
                if (rotated != bmp) bmp.recycle()
                bmp = rotated
            }
            bmp
        }.getOrNull()
    }

    fun saveJpeg(context: Context, bitmap: Bitmap, name: String): File? = runCatching {
        val dir = File(context.filesDir, "measurements").apply { mkdirs() }
        val f = File(dir, name)
        FileOutputStream(f).use { bitmap.compress(Bitmap.CompressFormat.JPEG, 92, it) }
        f
    }.getOrNull()

    fun cacheFile(context: Context, name: String): File = File(context.cacheDir, name)

    fun shareIntent(context: Context, file: File?, text: String): Intent {
        val send = Intent(Intent.ACTION_SEND).putExtra(Intent.EXTRA_TEXT, text)
        if (file != null && file.exists()) {
            val uri = FileProvider.getUriForFile(context, "${context.packageName}.fileprovider", file)
            send.setDataAndType(uri, "image/jpeg")
                .putExtra(Intent.EXTRA_STREAM, uri)
                .addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION)
        } else send.type = "text/plain"
        return Intent.createChooser(send, "Поделиться измерением")
    }

    private fun chipPaint() = Paint(Paint.ANTI_ALIAS_FLAG).apply {
        color = Color.argb(225, 11, 14, 19)
    }

    private fun textPaint(size: Float, color: Int) = Paint(Paint.ANTI_ALIAS_FLAG).apply {
        typeface = Typeface.create(Typeface.MONOSPACE, Typeface.BOLD)
        textSize = size
        this.color = color
    }

    /** Брендирует AR-скриншот: чип со значением + фирменная шкала. */
    fun annotateAr(src: Bitmap, label: String): Bitmap {
        val out = src.copy(Bitmap.Config.ARGB_8888, true)
        val c = Canvas(out)
        val w = out.width.toFloat(); val h = out.height.toFloat()
        val ts = w * 0.07f
        val tp = textPaint(ts, Color.parseColor("#C6FF3E"))
        val tw = tp.measureText(label)
        val pad = w * 0.035f
        val rect = RectF(w / 2 - tw / 2 - pad, h - ts - pad * 3.4f, w / 2 + tw / 2 + pad, h - pad * 1.4f)
        c.drawRoundRect(rect, pad, pad, chipPaint())
        c.drawText(label, w / 2 - tw / 2, h - pad * 2.2f, tp)
        val tick = Paint(Paint.ANTI_ALIAS_FLAG).apply {
            color = Color.parseColor("#C6FF3E"); strokeWidth = w * 0.004f
        }
        var x = rect.left + pad
        var i = 0
        while (x < rect.right - pad) {
            val tall = if (i % 5 == 0) ts * 0.22f else ts * 0.12f
            c.drawLine(x, rect.top + pad * 0.35f, x, rect.top + pad * 0.35f + tall, tick)
            x += w * 0.018f; i++
        }
        return out
    }

    /** Полный композит фото-измерения: база + маска + разметка + сегменты + подписи. */
    fun renderPhotoComposite(
        base: Bitmap,
        mask: Bitmap?,
        strokes: List<Stroke>,
        refPts: List<PointF>,
        objPts: List<PointF>,
        refLabel: String?,
        objLabel: String?
    ): Bitmap {
        val out = base.copy(Bitmap.Config.ARGB_8888, true)
        val c = Canvas(out)
        val minDim = minOf(out.width, out.height).toFloat()
        if (mask != null) c.drawBitmap(mask, null, Rect(0, 0, out.width, out.height), null)
        for (s in strokes) drawStroke(c, s, minDim)
        if (refPts.size == 2) drawSegment(c, refPts[0], refPts[1], Color.parseColor("#FFB300"), minDim, refLabel, dashed = true)
        if (objPts.size == 2) drawSegment(c, objPts[0], objPts[1], Color.parseColor("#C6FF3E"), minDim, objLabel, dashed = false)
        return out
    }

    fun drawStroke(c: Canvas, s: Stroke, minDim: Float) {
        if (s.points.isEmpty()) return
        val p = Paint(Paint.ANTI_ALIAS_FLAG).apply {
            style = Paint.Style.STROKE
            strokeCap = Paint.Cap.ROUND
            strokeJoin = Paint.Join.ROUND
            strokeWidth = s.widthRel * minDim
            color = s.color
            if (s.erase) xfermode = PorterDuffXfermode(PorterDuff.Mode.CLEAR)
        }
        if (s.points.size == 1) {
            val pt = s.points[0]
            val dot = Paint(p).apply { style = Paint.Style.FILL }
            c.drawCircle(pt.x, pt.y, p.strokeWidth / 2, dot)
            return
        }
        val path = Path().apply {
            moveTo(s.points[0].x, s.points[0].y)
            for (i in 1 until s.points.size) lineTo(s.points[i].x, s.points[i].y)
        }
        c.drawPath(path, p)
    }

    private fun drawSegment(
        c: Canvas, a: PointF, b: PointF, color: Int, minDim: Float, label: String?, dashed: Boolean
    ) {
        val line = Paint(Paint.ANTI_ALIAS_FLAG).apply {
            this.color = color
            strokeWidth = minDim * 0.006f
            style = Paint.Style.STROKE
            strokeCap = Paint.Cap.ROUND
            if (dashed) pathEffect = DashPathEffect(floatArrayOf(minDim * 0.02f, minDim * 0.014f), 0f)
        }
        c.drawLine(a.x, a.y, b.x, b.y, line)
        val dot = Paint(Paint.ANTI_ALIAS_FLAG).apply { this.color = color }
        val rim = Paint(Paint.ANTI_ALIAS_FLAG).apply { this.color = Color.WHITE }
        for (p in listOf(a, b)) {
            c.drawCircle(p.x, p.y, minDim * 0.014f, rim)
            c.drawCircle(p.x, p.y, minDim * 0.010f, dot)
        }
        if (label != null) {
            val ts = minDim * 0.045f
            val tp = textPaint(ts, color)
            val tw = tp.measureText(label)
            val pad = ts * 0.5f
            var cx = (a.x + b.x) / 2 - tw / 2 - pad
            var cy = (a.y + b.y) / 2 - ts - pad * 2.6f
            cx = cx.coerceIn(pad, c.width - tw - pad * 3)
            cy = cy.coerceIn(pad, c.height - ts - pad * 3)
            c.drawRoundRect(
                RectF(cx, cy, cx + tw + pad * 2, cy + ts + pad * 1.6f),
                pad, pad, chipPaint()
            )
            c.drawText(label, cx + pad, cy + pad * 0.8f + ts, tp)
        }
    }
}
