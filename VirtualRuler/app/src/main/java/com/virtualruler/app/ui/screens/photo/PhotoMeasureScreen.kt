package com.virtualruler.app.ui.screens.photo

import android.app.Application
import android.graphics.Bitmap
import android.graphics.PointF
import android.net.Uri
import androidx.activity.compose.BackHandler
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.PickVisualMediaRequest
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.foundation.Canvas
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.gestures.*
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.foundation.verticalScroll
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.rounded.*
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.draw.clipToBounds
import androidx.compose.ui.geometry.CornerRadius
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.geometry.Size
import androidx.compose.ui.graphics.*
import androidx.compose.ui.graphics.drawscope.Stroke as DrawStroke
import androidx.compose.ui.graphics.vector.ImageVector
import androidx.compose.ui.hapticfeedback.HapticFeedbackType
import androidx.compose.ui.input.pointer.pointerInput
import androidx.compose.ui.layout.onSizeChanged
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.platform.LocalHapticFeedback
import androidx.compose.ui.text.TextStyle
import androidx.compose.ui.text.drawText
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.input.KeyboardType
import androidx.compose.ui.text.rememberTextMeasurer
import androidx.compose.ui.unit.*
import androidx.core.content.FileProvider
import androidx.lifecycle.ViewModel
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import androidx.lifecycle.viewModelScope
import androidx.lifecycle.viewmodel.compose.viewModel
import com.google.gson.JsonArray
import com.google.gson.JsonObject
import com.virtualruler.app.data.MeasurementRepository
import com.virtualruler.app.data.SegmentationRemote
import com.virtualruler.app.data.SettingsRepository
import com.virtualruler.app.domain.*
import com.virtualruler.app.ui.*
import com.virtualruler.app.ui.theme.MonoSmall
import com.virtualruler.app.ui.theme.ValueStyle
import com.virtualruler.app.ui.theme.pal
import com.virtualruler.app.util.ImageUtils
import com.virtualruler.app.util.SoundFeedback
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.flow.*
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext
import java.io.ByteArrayOutputStream
import java.io.File
import java.io.FileOutputStream
import kotlin.math.hypot
import kotlin.math.roundToInt

class PhotoViewModel(
    private val app: Application,
    private val repo: MeasurementRepository,
    private val settingsRepo: SettingsRepository
) : ViewModel() {
    val settings = settingsRepo.flow.stateIn(viewModelScope, SharingStarted.Eagerly, AppSettings())
    var editor by mutableStateOf<PhotoEditorState?>(null); private set
    var loading by mutableStateOf(false); private set
    var segmenting by mutableStateOf(false); private set
    var saving by mutableStateOf(false); private set
    private val _msg = MutableStateFlow<String?>(null)
    val msg: StateFlow<String?> = _msg
    fun consumeMsg() { _msg.value = null }

    fun load(uri: Uri) {
        loading = true
        viewModelScope.launch {
            val bmp = withContext(Dispatchers.IO) { ImageUtils.decode(app, uri) }
            loading = false
            if (bmp == null) { _msg.value = "Не удалось открыть изображение"; return@launch }
            editor = PhotoEditorState(bmp)
        }
    }

    fun close() { editor = null }

    private fun payloadJson(e: PhotoEditorState): String {
        fun pts(list: List<PointF>) = JsonArray().apply {
            list.forEach { p -> add(JsonArray().apply { add(p.x); add(p.y) }) }
        }
        return JsonObject().apply {
            addProperty("refPx", e.refPx ?: 0f)
            addProperty("objPx", e.objPx ?: 0f)
            addProperty("refMeters", e.refMeters ?: 0.0)
            add("ref", pts(e.refPoints)); add("obj", pts(e.objPoints))
        }.toString()
    }

    private fun composite(e: PhotoEditorState): Bitmap {
        val s = settings.value
        val refLabel = e.refMeters?.let { "Эталон: " + MeasureMath.formatWithUnit(it, s) }
        val objLabel = e.resultMeters?.let { "Объект: " + MeasureMath.formatWithUnit(it, s) }
        return ImageUtils.renderPhotoComposite(
            e.bitmap, e.maskBitmap, e.strokes.toList(), e.refPoints, e.objPoints, refLabel, objLabel
        )
    }

    fun save(onDone: (String) -> Unit) {
        val e = editor ?: return
        val meters = e.resultMeters ?: return
        saving = true
        viewModelScope.launch {
            val bmp = withContext(Dispatchers.Default) { composite(e) }
            val note = "Фото • эталон " + (e.refMeters?.let { MeasureMath.formatWithUnit(it, settings.value) } ?: "—")
            val m = repo.save(MeasureMode.PHOTO, meters, bmp, note, payloadJson(e))
            saving = false
            if (m != null) { SoundFeedback.confirm(); onDone(MeasureMath.formatWithUnit(meters, settings.value)) }
            else _msg.value = "Ошибка сохранения"
        }
    }

    fun share(onIntent: (File, String) -> Unit) {
        val e = editor ?: return
        val meters = e.resultMeters ?: return
        viewModelScope.launch {
            val bmp = withContext(Dispatchers.Default) { composite(e) }
            val f = withContext(Dispatchers.IO) {
                val file = ImageUtils.cacheFile(app, "share_photo.jpg")
                FileOutputStream(file).use { bmp.compress(Bitmap.CompressFormat.JPEG, 92, it) }
                file
            }
            onIntent(f, "Виртуальная линейка: " + MeasureMath.formatWithUnit(meters, settings.value) + " (по фото)")
        }
    }

    fun autoSegment() {
        val e = editor ?: return
        val url = settings.value.serverUrl
        if (url.isBlank() || segmenting) return
        segmenting = true
        viewModelScope.launch {
            val jpeg = withContext(Dispatchers.IO) {
                ByteArrayOutputStream().use { e.bitmap.compress(Bitmap.CompressFormat.JPEG, 85, it); it.toByteArray() }
            }
            val result = SegmentationRemote.segment(url, jpeg)
            segmenting = false
            result.onSuccess { e.setMask(it); SoundFeedback.tick(); _msg.value = "Маска получена — уточните кистью" }
                .onFailure { _msg.value = "Нейросервер: ${it.message ?: "ошибка соединения"}" }
        }
    }
}

@Composable
fun PhotoMeasureScreen(onBack: () -> Unit) {
    val context = LocalContext.current
    val vm: PhotoViewModel = viewModel(factory = appViewModel {
        PhotoViewModel(it.app, it.measurements, it.settings)
    })
    val settings by vm.settings.collectAsStateWithLifecycle()
    val msg by vm.msg.collectAsStateWithLifecycle()
    val p = pal()
    val snackbar = remember { SnackbarHostState() }
    val scope = rememberCoroutineScope()
    var captureUri by rememberSaveable { mutableStateOf<String?>(null) }
    var confirmExit by remember { mutableStateOf(false) }

    val pick = rememberLauncherForActivityResult(ActivityResultContracts.PickVisualMedia()) { uri ->
        if (uri != null) vm.load(uri)
    }
    val takePicture = rememberLauncherForActivityResult(ActivityResultContracts.TakePicture()) { ok ->
        val u = captureUri?.let(Uri::parse)
        if (ok && u != null) vm.load(u)
    }

    LaunchedEffect(msg) { msg?.let { snackbar.showSnackbar(it); vm.consumeMsg() } }

    val editor = vm.editor
    BackHandler(enabled = editor != null) {
        if (editor != null && editor.hasMarkup) confirmExit = true else vm.close()
    }
    if (confirmExit) {
        ConfirmDialog(
            "Закрыть без сохранения?", "Разметка и эталон будут потеряны.",
            "Закрыть", onConfirm = { confirmExit = false; vm.close() }, onDismiss = { confirmExit = false }
        )
    }

    Scaffold(containerColor = p.bg, snackbarHost = { SnackbarHost(snackbar) }) { padding ->
        Box(Modifier.fillMaxSize().padding(padding)) {
            if (editor == null) {
                PickerContent(
                    loading = vm.loading,
                    onGallery = { pick.launch(PickVisualMediaRequest(ActivityResultContracts.PickVisualMedia.ImageOnly)) },
                    onCamera = {
                        runCatching {
                            val f = ImageUtils.cacheFile(context, "capture.jpg")
                            val uri = FileProvider.getUriForFile(context, "${context.packageName}.fileprovider", f)
                            captureUri = uri.toString()
                            takePicture.launch(uri)
                        }.onFailure { scope.launch { snackbar.showSnackbar("Камера недоступна на устройстве") } }
                    },
                    onBack = onBack
                )
            } else {
                EditorContent(
                    editor = editor, settings = settings, vm = vm,
                    onBack = { if (editor.hasMarkup) confirmExit = true else vm.close() },
                    onSaved = { label -> scope.launch { snackbar.showSnackbar("Сохранено: $label") } },
                    onShare = { f, text ->
                        runCatching { context.startActivity(ImageUtils.shareIntent(context, f, text)) }
                    }
                )
            }
        }
    }
}

@Composable
private fun PickerContent(loading: Boolean, onGallery: () -> Unit, onCamera: () -> Unit, onBack: () -> Unit) {
    val p = pal()
    Box(Modifier.fillMaxSize()) {
        GlowBackground(Modifier.fillMaxSize())
        Column(
            Modifier.fillMaxSize().verticalScroll(rememberScrollState()).padding(20.dp),
            verticalArrangement = Arrangement.spacedBy(16.dp)
        ) {
            Row(verticalAlignment = Alignment.CenterVertically) {
                IconButton(onBack) { Icon(Icons.Rounded.ArrowBack, "Назад", tint = p.text) }
                Column {
                    Text("Измерение по фото", color = p.text, fontWeight = FontWeight.Bold, fontSize = 20.sp)
                    TickStrip(Modifier.width(90.dp), height = 8)
                }
            }
            ModeCard(
                "Из галереи", "Выберите готовый снимок объекта с эталоном в кадре.",
                Icons.Rounded.PhotoLibrary,
                listOf(Color(0xFF007C91), Color(0xFF29D3E8), Color(0xFFC6FF3E)),
                onGallery, Modifier.fillMaxWidth().stagedEntrance(0)
            )
            ModeCard(
                "Сделать снимок", "Сфотографируйте объект так, чтобы эталон лежал в той же плоскости.",
                Icons.Rounded.PhotoCamera,
                listOf(Color(0xFFB26A00), Color(0xFFFFB300), Color(0xFFFF3D81)),
                onCamera, Modifier.fillMaxWidth().stagedEntrance(1)
            )
            Column(
                Modifier.fillMaxWidth().stagedEntrance(2)
                    .clip(RoundedCornerShape(18.dp)).background(p.surface)
                    .border(1.dp, p.outline, RoundedCornerShape(18.dp)).padding(16.dp)
            ) {
                SectionHeader("Как это работает")
                Spacer(Modifier.height(10.dp))
                Text(
                    "1. Положите рядом с объектом предмет известного размера — банковскую карту (85,6 мм), " +
                        "монету 10 ₽ (22 мм) или лист A4 (297 мм).\n" +
                        "2. Отметьте эталон двумя точками и введите его длину.\n" +
                        "3. Отметьте объект двумя точками — длина посчитается по масштабу k = Lэт / pэт.\n\n" +
                        "Эталон и объект должны лежать примерно в одной плоскости, иначе перспектива внесёт ошибку.",
                    color = p.dim, fontSize = 13.sp, lineHeight = 20.sp
                )
            }
            if (loading) {
                Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.Center) {
                    CircularProgressIndicator(color = p.lime, modifier = Modifier.size(30.dp), strokeWidth = 3.dp)
                }
            }
        }
    }
}

@Composable
private fun EditorContent(
    editor: PhotoEditorState, settings: AppSettings, vm: PhotoViewModel,
    onBack: () -> Unit, onSaved: (String) -> Unit, onShare: (File, String) -> Unit
) {
    val p = pal()
    val haptic = LocalHapticFeedback.current
    val tm = rememberTextMeasurer()

    Column(Modifier.fillMaxSize()) {
        Row(
            Modifier.fillMaxWidth().background(p.surface).padding(horizontal = 6.dp, vertical = 4.dp),
            verticalAlignment = Alignment.CenterVertically
        ) {
            IconButton(onBack) { Icon(Icons.Rounded.Close, "Закрыть", tint = p.text) }
            Text("Разметка фото", color = p.text, fontWeight = FontWeight.Bold, modifier = Modifier.weight(1f))
            if (settings.serverUrl.isNotBlank()) {
                TextButton(onClick = vm::autoSegment, enabled = !vm.segmenting) {
                    if (vm.segmenting) CircularProgressIndicator(Modifier.size(16.dp), color = p.cyan, strokeWidth = 2.dp)
                    else Icon(Icons.Rounded.AutoAwesome, null, tint = p.cyan, modifier = Modifier.size(18.dp))
                    Spacer(Modifier.width(6.dp))
                    Text("Автоконтур β", color = p.cyan, fontSize = 12.sp)
                }
            }
            IconButton(editor::resetView) { Icon(Icons.Rounded.CenterFocusStrong, "Сброс вида", tint = p.dim) }
        }

        Box(
            Modifier.weight(1f).fillMaxWidth().clipToBounds().background(p.surface2)
                .onSizeChanged { editor.viewSize = it }
                .pointerInput(editor) {
                    awaitEachGesture {
                        val down = awaitFirstDown()
                        down.consume()
                        val tool = editor.tool
                        var lastPos = down.position
                        var totalMove = 0f
                        var multi = false
                        val live = if (tool == PhotoTool.BRUSH || tool == PhotoTool.ERASER)
                            ArrayList<PointF>().apply {
                                val ip = editor.screenToImage(down.position)
                                add(PointF(ip.x, ip.y))
                                editor.liveStroke = toList(); editor.liveRevision++
                            } else null
                        do {
                            val event = awaitPointerEvent()
                            val changes = event.changes
                            if (changes.count { it.pressed } >= 2) {
                                multi = true
                                editor.liveStroke = null; live?.clear()
                                val z = event.calculateZoom()
                                val pan = event.calculatePan()
                                val c = event.calculateCentroid(useCurrent = false)
                                editor.applyTransform(z, pan, c)
                                changes.forEach { it.consume() }
                            } else {
                                val ch = changes.firstOrNull() ?: break
                                if (ch.pressed) {
                                    val delta = ch.position - ch.previousPosition
                                    totalMove += hypot(delta.x, delta.y)
                                    if (live != null && !multi) {
                                        val ip = editor.screenToImage(ch.position)
                                        live.add(PointF(ip.x, ip.y))
                                        editor.liveStroke = live.toList(); editor.liveRevision++
                                        ch.consume()
                                    } else if (!multi && totalMove > 8f) {
                                        editor.pan(delta)
                                        ch.consume()
                                    }
                                    lastPos = ch.position
                                }
                            }
                        } while (changes.any { it.pressed })
                        editor.liveStroke = null; editor.liveRevision++
                        if (live != null && !multi && live.isNotEmpty()) {
                            editor.commitLive(live, tool == PhotoTool.ERASER)
                        } else if (!multi && totalMove <= 8f) {
                            val ip = editor.screenToImage(lastPos)
                            val pt = PointF(ip.x, ip.y)
                            when (tool) {
                                PhotoTool.REF -> {
                                    editor.placeRef(pt); SoundFeedback.tick()
                                    haptic.performHapticFeedback(HapticFeedbackType.LongPress)
                                }
                                PhotoTool.MEASURE -> {
                                    editor.placeObj(pt); SoundFeedback.tick()
                                    haptic.performHapticFeedback(HapticFeedbackType.LongPress)
                                }
                                else -> {}
                            }
                        }
                    }
                }
        ) {
            Canvas(Modifier.fillMaxSize()) {
                if (editor.viewSize == IntSize.Zero) return@Canvas
                val s = editor.scale
                val dw = (editor.imgW * s).roundToInt().coerceAtLeast(1)
                val dh = (editor.imgH * s).roundToInt().coerceAtLeast(1)
                val cx = size.width / 2 + editor.offset.x
                val cy = size.height / 2 + editor.offset.y
                val dstOffset = IntOffset((cx - dw / 2f).roundToInt(), (cy - dh / 2f).roundToInt())
                val dstSize = IntSize(dw, dh)
                drawImage(editor.image, dstOffset = dstOffset, dstSize = dstSize, filterQuality = FilterQuality.Medium)
                editor.maskImage?.let {
                    drawImage(it, dstOffset = dstOffset, dstSize = dstSize, filterQuality = FilterQuality.Medium)
                }
                editor.overlayImage?.let {
                    drawImage(it, dstOffset = dstOffset, dstSize = dstSize, filterQuality = FilterQuality.Medium)
                }

                val live = editor.liveStroke
                if (live != null && live.isNotEmpty()) {
                    val erase = editor.tool == PhotoTool.ERASER
                    val col = if (erase) p.surface2 else editor.brushColor
                    val w = editor.brushWidth * minOf(editor.imgW, editor.imgH) * s
                    if (live.size == 1) {
                        drawCircle(col, w / 2, editor.imageToScreen(live[0]))
                    } else {
                        val path = Path().apply {
                            val p0 = editor.imageToScreen(live[0]); moveTo(p0.x, p0.y)
                            for (i in 1 until live.size) {
                                val pi = editor.imageToScreen(live[i]); lineTo(pi.x, pi.y)
                            }
                        }
                        drawPath(path, col, style = DrawStroke(w, cap = StrokeCap.Round, join = StrokeJoin.Round))
                    }
                }

                fun segment(pts: List<PointF>, color: Color, label: String?, dashed: Boolean) {
                    if (pts.isEmpty()) return
                    val sp = pts.map(editor::imageToScreen)
                    sp.forEach { pt ->
                        drawCircle(Color.White, 8.dp.toPx(), pt)
                        drawCircle(color, 6.dp.toPx(), pt)
                    }
                    if (sp.size == 2) {
                        drawLine(
                            color, sp[0], sp[1], 3.dp.toPx(),
                            pathEffect = if (dashed) PathEffect.dashPathEffect(floatArrayOf(14f, 10f), 0f) else null
                        )
                        if (label != null) {
                            val mid = Offset((sp[0].x + sp[1].x) / 2, (sp[0].y + sp[1].y) / 2)
                            val tl = tm.measure(
                                label,
                                TextStyle(
                                    fontFamily = FontFamily.Monospace, fontWeight = FontWeight.Bold,
                                    fontSize = 12.sp, color = p.onLime
                                )
                            )
                            val pad = 6.dp.toPx()
                            val topLeft = Offset(
                                (mid.x - tl.size.width / 2 - pad).coerceIn(4f, size.width - tl.size.width - pad * 2 - 4f),
                                (mid.y - tl.size.height - pad * 3.4f).coerceIn(4f, size.height - tl.size.height - pad * 2 - 4f)
                            )
                            drawRoundRect(
                                color, topLeft,
                                Size(tl.size.width + pad * 2, tl.size.height + pad * 1.4f),
                                CornerRadius(8.dp.toPx())
                            )
                            drawText(tl, topLeft = Offset(topLeft.x + pad, topLeft.y + pad * 0.7f))
                        }
                    }
                }
                segment(
                    editor.refPoints, p.amber,
                    editor.refMeters?.let { "Эталон " + MeasureMath.formatWithUnit(it, settings) } ?: "Эталон: точка 2?",
                    true
                )
                segment(
                    editor.objPoints, p.lime,
                    editor.resultMeters?.let { MeasureMath.formatWithUnit(it, settings) } ?: "Объект: точка 2?",
                    false
                )
            }
            Box(
                Modifier.align(Alignment.TopEnd).padding(10.dp)
                    .clip(RoundedCornerShape(8.dp)).background(Color.Black.copy(alpha = 0.55f))
                    .padding(horizontal = 8.dp, vertical = 4.dp)
            ) { Text("×${"%.1f".format(editor.zoom)}", style = MonoSmall, color = Color.White) }

            val hint = when (editor.tool) {
                PhotoTool.REF -> if (editor.refPoints.size < 2) "Коснитесь двух концов эталона (${editor.refPoints.size}/2)" else "Эталон задан — можно переотметить"
                PhotoTool.MEASURE -> if (editor.objPoints.size < 2) "Коснитесь двух концов объекта (${editor.objPoints.size}/2)" else "Объект отмечен"
                PhotoTool.BRUSH -> "Рисуйте одним пальцем • два пальца — масштаб"
                PhotoTool.ERASER -> "Стирайте разметку • два пальца — масштаб"
            }
            Box(
                Modifier.align(Alignment.BottomCenter).padding(10.dp)
                    .clip(RoundedCornerShape(10.dp)).background(Color.Black.copy(alpha = 0.6f))
                    .padding(horizontal = 12.dp, vertical = 6.dp)
            ) { Text(hint, color = Color.White, fontSize = 12.sp) }
        }

        Column(Modifier.fillMaxWidth().background(p.surface).padding(horizontal = 12.dp, vertical = 10.dp)) {
            Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                ToolChip(Icons.Rounded.CreditCard, "Эталон", editor.tool == PhotoTool.REF, p.amber, Modifier.weight(1f)) { editor.tool = PhotoTool.REF }
                ToolChip(Icons.Rounded.Straighten, "Объект", editor.tool == PhotoTool.MEASURE, p.limeText, Modifier.weight(1f)) { editor.tool = PhotoTool.MEASURE }
                ToolChip(Icons.Rounded.Brush, "Кисть", editor.tool == PhotoTool.BRUSH, p.cyan, Modifier.weight(1f)) { editor.tool = PhotoTool.BRUSH }
                ToolChip(Icons.Rounded.AutoFixNormal, "Ластик", editor.tool == PhotoTool.ERASER, p.magenta, Modifier.weight(1f)) { editor.tool = PhotoTool.ERASER }
                ToolChip(Icons.Rounded.Palette, "Палитра", editor.paletteOpen, p.dim, Modifier.weight(1f)) { editor.paletteOpen = !editor.paletteOpen }
            }
            if (editor.paletteOpen || editor.tool == PhotoTool.BRUSH || editor.tool == PhotoTool.ERASER) {
                Spacer(Modifier.height(10.dp))
                Row(verticalAlignment = Alignment.CenterVertically) {
                    BrushPalette.forEach { c ->
                        Box(
                            Modifier.size(30.dp).clip(CircleShape).background(c)
                                .border(
                                    if (editor.brushColor == c) 3.dp else 1.dp,
                                    if (editor.brushColor == c) p.text else p.outline, CircleShape
                                )
                                .clickable { editor.brushColor = c; editor.tool = PhotoTool.BRUSH }
                        )
                        Spacer(Modifier.width(8.dp))
                    }
                    Spacer(Modifier.weight(1f))
                    Text("толщ.", style = MonoSmall, color = p.dim)
                }
                Slider(
                    value = editor.brushWidth, onValueChange = { editor.brushWidth = it },
                    valueRange = 0.003f..0.04f,
                    colors = SliderDefaults.colors(thumbColor = p.lime, activeTrackColor = p.lime)
                )
            }
            Spacer(Modifier.height(6.dp))
            Row(horizontalArrangement = Arrangement.spacedBy(8.dp), verticalAlignment = Alignment.CenterVertically) {
                IconButton(onClick = editor::undo, enabled = editor.strokes.isNotEmpty()) {
                    Icon(Icons.Rounded.Undo, "Отменить", tint = if (editor.strokes.isNotEmpty()) p.text else p.outline)
                }
                IconButton(onClick = editor::redo) { Icon(Icons.Rounded.Redo, "Повторить", tint = p.dim) }
                IconButton(onClick = editor::clearStrokes, enabled = editor.hasMarkup) {
                    Icon(Icons.Rounded.DeleteSweep, "Очистить разметку", tint = if (editor.hasMarkup) p.danger else p.outline)
                }
                if (editor.refMeters != null) {
                    StatusChip(p.amber, "эт: " + MeasureMath.formatWithUnit(editor.refMeters!!, settings))
                }
                Spacer(Modifier.weight(1f))
                if (editor.refPoints.size == 2 && editor.refMeters == null) {
                    Button(
                        onClick = { editor.showRefDialog = true },
                        colors = ButtonDefaults.buttonColors(containerColor = p.amber, contentColor = p.onLime),
                        shape = RoundedCornerShape(12.dp)
                    ) { Text("Задать длину", fontWeight = FontWeight.Bold, fontSize = 13.sp) }
                }
            }
            val result = editor.resultMeters
            if (result != null) {
                Spacer(Modifier.height(8.dp))
                Column(
                    Modifier.fillMaxWidth().clip(RoundedCornerShape(16.dp)).background(p.surface2)
                        .border(1.dp, p.lime.copy(alpha = 0.4f), RoundedCornerShape(16.dp)).padding(14.dp)
                ) {
                    Text(
                        MeasureMath.format(result, settings.unit, settings.precision) + " " + settings.unit.label,
                        style = ValueStyle.copy(fontSize = 34.sp), color = p.limeText
                    )
                    Text(
                        "ref ${editor.refPx!!.roundToInt()} px • obj ${editor.objPx!!.roundToInt()} px • k = " +
                            "%.3f".format((editor.refMeters!! * 1000) / editor.refPx!!) + " мм/px",
                        style = MonoSmall, color = p.dim
                    )
                    Spacer(Modifier.height(10.dp))
                    Row(horizontalArrangement = Arrangement.spacedBy(10.dp)) {
                        Button(
                            onClick = { vm.save(onSaved) }, enabled = !vm.saving,
                            modifier = Modifier.weight(1f), shape = RoundedCornerShape(14.dp),
                            colors = ButtonDefaults.buttonColors(containerColor = p.lime, contentColor = p.onLime)
                        ) {
                            Icon(Icons.Rounded.Save, null, Modifier.size(18.dp))
                            Spacer(Modifier.width(6.dp)); Text("Сохранить", fontWeight = FontWeight.Bold)
                        }
                        OutlinedButton(
                            onClick = { vm.share(onShare) }, modifier = Modifier.weight(1f),
                            shape = RoundedCornerShape(14.dp)
                        ) {
                            Icon(Icons.Rounded.Share, null, Modifier.size(18.dp), tint = p.cyan)
                            Spacer(Modifier.width(6.dp)); Text("Отправить", color = p.text)
                        }
                    }
                }
            }
        }
    }

    if (editor.showRefDialog) RefLengthDialog(editor, settings)
}

@Composable
private fun ToolChip(
    icon: ImageVector, label: String, active: Boolean, color: Color,
    modifier: Modifier, onClick: () -> Unit
) {
    val p = pal()
    Column(
        modifier.clip(RoundedCornerShape(12.dp))
            .background(if (active) color.copy(alpha = 0.18f) else p.surface2)
            .border(1.dp, if (active) color else p.outline, RoundedCornerShape(12.dp))
            .clickable(onClick = onClick).padding(vertical = 8.dp),
        horizontalAlignment = Alignment.CenterHorizontally
    ) {
        Icon(icon, label, tint = if (active) color else p.dim, modifier = Modifier.size(20.dp))
        Spacer(Modifier.height(3.dp))
        Text(label, fontSize = 10.sp, color = if (active) color else p.dim, fontWeight = FontWeight.SemiBold)
    }
}

@Composable
private fun RefLengthDialog(editor: PhotoEditorState, settings: AppSettings) {
    val p = pal()
    var text by remember { mutableStateOf("") }
    var err by remember { mutableStateOf(false) }
    val presets = listOf(
        "Карта · 85,6 мм" to 0.0856,
        "Монета 10 ₽ · 22 мм" to 0.022,
        "A4 · 297 мм" to 0.297
    )
    AlertDialog(
        onDismissRequest = { editor.showRefDialog = false },
        containerColor = p.surface,
        title = { Text("Длина эталона", color = p.text, fontWeight = FontWeight.Bold) },
        text = {
            Column {
                Text("Расстояние между точками: ${editor.refPx?.roundToInt() ?: 0} px", style = MonoSmall, color = p.dim)
                Spacer(Modifier.height(12.dp))
                OutlinedTextField(
                    value = text, onValueChange = { text = it; err = false },
                    label = { Text("Длина, " + settings.unit.label) },
                    isError = err,
                    keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Decimal),
                    singleLine = true, modifier = Modifier.fillMaxWidth()
                )
                if (err) Text("Введите число больше нуля", color = p.danger, fontSize = 12.sp)
                Spacer(Modifier.height(10.dp))
                presets.forEach { (label, meters) ->
                    AssistChip(
                        onClick = {
                            text = "%.2f".format(MeasureMath.toUnit(meters, settings.unit)).replace('.', ',')
                            err = false
                        },
                        label = { Text(label, fontSize = 12.sp) },
                        modifier = Modifier.padding(bottom = 6.dp)
                    )
                }
            }
        },
        confirmButton = {
            TextButton(onClick = {
                val v = text.replace(',', '.').toDoubleOrNull()
                if (v == null || v <= 0.0) { err = true; return@TextButton }
                editor.refMeters = v / settings.unit.perMeter
                editor.showRefDialog = false
                editor.tool = PhotoTool.MEASURE
                SoundFeedback.tick()
            }) { Text("Применить", color = p.limeText, fontWeight = FontWeight.Bold) }
        },
        dismissButton = {
            TextButton(onClick = { editor.showRefDialog = false }) { Text("Позже", color = p.dim) }
        }
    )
}
