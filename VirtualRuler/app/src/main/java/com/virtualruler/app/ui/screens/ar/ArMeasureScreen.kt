package com.virtualruler.app.ui.screens.ar

import android.Manifest
import android.app.Activity
import android.content.pm.PackageManager
import android.graphics.Bitmap
import android.opengl.GLSurfaceView
import android.os.Handler
import android.os.Looper
import android.view.PixelCopy
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.animation.animateColorAsState
import androidx.compose.animation.core.*
import androidx.compose.foundation.Canvas
import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.rounded.*
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.drawscope.Stroke
import androidx.compose.ui.graphics.vector.ImageVector
import androidx.compose.ui.hapticfeedback.HapticFeedbackType
import androidx.compose.ui.layout.layout
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.platform.LocalHapticFeedback
import androidx.compose.ui.platform.LocalLifecycleOwner
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.compose.ui.viewinterop.AndroidView
import androidx.core.content.ContextCompat
import androidx.lifecycle.Lifecycle
import androidx.lifecycle.LifecycleEventObserver
import androidx.lifecycle.ViewModel
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import androidx.lifecycle.viewModelScope
import androidx.lifecycle.viewmodel.compose.viewModel
import com.google.ar.core.ArCoreApk
import com.google.gson.JsonArray
import com.google.gson.JsonObject
import com.virtualruler.app.data.MeasurementRepository
import com.virtualruler.app.data.SettingsRepository
import com.virtualruler.app.domain.*
import com.virtualruler.app.ui.*
import com.virtualruler.app.ui.theme.ValueStyle
import com.virtualruler.app.ui.theme.pal
import com.virtualruler.app.util.ImageUtils
import com.virtualruler.app.util.SoundFeedback
import kotlinx.coroutines.delay
import kotlinx.coroutines.flow.*
import kotlinx.coroutines.launch
import kotlinx.coroutines.suspendCancellableCoroutine
import java.io.FileOutputStream
import kotlin.coroutines.resume
import kotlin.math.hypot
import kotlin.math.roundToInt

class ArViewModel(
    private val repo: MeasurementRepository,
    private val settingsRepo: SettingsRepository
) : ViewModel() {
    val settings = settingsRepo.flow.stateIn(viewModelScope, SharingStarted.Eagerly, AppSettings())
    private val _ui = MutableStateFlow(ArFrameInfo())
    val ui: StateFlow<ArFrameInfo> = _ui
    private val _grid = MutableStateFlow(true)
    val grid: StateFlow<Boolean> = _grid
    private val _error = MutableStateFlow<String?>(null)
    val error: StateFlow<String?> = _error
    private val _toast = MutableStateFlow<String?>(null)
    val toast: StateFlow<String?> = _toast
    var saving by mutableStateOf(false); private set

    init { viewModelScope.launch { _grid.value = settingsRepo.flow.first().showGrid } }

    fun onFrame(info: ArFrameInfo) { _ui.value = info }
    fun onError(msg: String) { if (msg.contains("Вспышка")) _toast.value = msg else _error.value = msg }
    fun consumeToast() { _toast.value = null }
    fun clearError() { _error.value = null }
    fun setGrid(v: Boolean) { _grid.value = v }
    fun cycleUnit() {
        val cur = settings.value.unit
        val next = UnitSystem.entries[(cur.ordinal + 1) % UnitSystem.entries.size]
        viewModelScope.launch { settingsRepo.setUnit(next) }
    }
    fun toggleSound() { viewModelScope.launch { settingsRepo.setSound(!settings.value.sound) } }

    fun pointsJson(): String? {
        val u = _ui.value
        val a = u.ax ?: return null; val b = u.bx ?: return null
        fun arr(p: FloatArray) = JsonArray().apply { p.forEach { add(it) } }
        return JsonObject().apply {
            add("a", arr(a)); add("b", arr(b)); addProperty("units", "m")
        }.toString()
    }

    suspend fun save(bitmap: Bitmap): String? {
        val u = _ui.value
        val d = u.distanceM ?: return null
        saving = true
        val s = settings.value
        val label = MeasureMath.formatWithUnit(d.toDouble(), s)
        val annotated = ImageUtils.annotateAr(bitmap, label)
        val m = repo.save(MeasureMode.AR, d.toDouble(), annotated, "AR • 2 точки", pointsJson())
        saving = false
        if (m != null) SoundFeedback.confirm()
        return m?.let { label }
    }
}

private suspend fun captureSurface(view: GLSurfaceView): Bitmap? =
    suspendCancellableCoroutine { cont ->
        try {
            val bmp = Bitmap.createBitmap(
                view.width.coerceAtLeast(1), view.height.coerceAtLeast(1), Bitmap.Config.ARGB_8888
            )
            PixelCopy.request(view, bmp, { result ->
                cont.resume(if (result == PixelCopy.SUCCESS) bmp else null)
            }, Handler(Looper.getMainLooper()))
        } catch (e: Exception) { cont.resume(null) }
    }

private enum class Stage { CHECKING, PERMISSION, INSTALL, UNSUPPORTED, READY }

@Composable
fun ArMeasureScreen(onBack: () -> Unit, onOpenPhoto: () -> Unit) {
    val context = LocalContext.current
    val activity = context as Activity
    val vm: ArViewModel = viewModel(factory = appViewModel { ArViewModel(it.measurements, it.settings) })
    val ui by vm.ui.collectAsStateWithLifecycle()
    val settings by vm.settings.collectAsStateWithLifecycle()
    val grid by vm.grid.collectAsStateWithLifecycle()
    val error by vm.error.collectAsStateWithLifecycle()
    val toast by vm.toast.collectAsStateWithLifecycle()
    val p = pal()
    val scope = rememberCoroutineScope()
    val snackbar = remember { SnackbarHostState() }
    val haptic = LocalHapticFeedback.current

    var stage by remember { mutableStateOf(Stage.CHECKING) }
    var installRequested by remember { mutableStateOf(false) }
    var viewKey by remember { mutableIntStateOf(0) }
    var renderer by remember { mutableStateOf<ArCoreRenderer?>(null) }
    var glView by remember { mutableStateOf<GLSurfaceView?>(null) }

    val permLauncher = rememberLauncherForActivityResult(ActivityResultContracts.RequestPermission()) { granted ->
        stage = if (granted) Stage.READY else Stage.PERMISSION
    }

    LaunchedEffect(stage) {
        if (stage != Stage.CHECKING) return@LaunchedEffect
        var result: ArCoreApk.Availability? = null
        repeat(14) {
            val a = ArCoreApk.getInstance().checkAvailability(context)
            if (a != ArCoreApk.Availability.UNKNOWN_CHECKING) { result = a; return@repeat }
            delay(300)
        }
        stage = when (result) {
            ArCoreApk.Availability.SUPPORTED_INSTALLED ->
                if (ContextCompat.checkSelfPermission(context, Manifest.permission.CAMERA) == PackageManager.PERMISSION_GRANTED)
                    Stage.READY else Stage.PERMISSION
            ArCoreApk.Availability.SUPPORTED_NOT_INSTALLED,
            ArCoreApk.Availability.SUPPORTED_APK_TOO_OLD -> Stage.INSTALL
            else -> Stage.UNSUPPORTED
        }
    }

    val lifecycleOwner = LocalLifecycleOwner.current
    DisposableEffect(lifecycleOwner) {
        val obs = LifecycleEventObserver { _, e ->
            if (e == Lifecycle.Event.ON_RESUME && installRequested) {
                installRequested = false
                stage = Stage.CHECKING
            }
        }
        lifecycleOwner.lifecycle.addObserver(obs)
        onDispose { lifecycleOwner.lifecycle.removeObserver(obs) }
    }

    LaunchedEffect(toast) { toast?.let { snackbar.showSnackbar(it); vm.consumeToast() } }

    var prevCount by remember { mutableIntStateOf(0) }
    LaunchedEffect(ui.pointCount) {
        if (ui.pointCount > prevCount) {
            SoundFeedback.tick()
            haptic.performHapticFeedback(HapticFeedbackType.LongPress)
        }
        prevCount = ui.pointCount
    }

    Box(Modifier.fillMaxSize().background(Color.Black)) {
        when {
            error != null -> StatusCard(
                Icons.Rounded.ErrorOutline, "AR-сессия остановлена", error!!,
                primary = "Перезапустить" to { vm.clearError(); viewKey++; stage = Stage.CHECKING },
                secondary = "К фото-режиму" to onOpenPhoto, onBack = onBack
            )
            stage == Stage.CHECKING -> StatusCard(
                Icons.Rounded.HourglassEmpty, "Проверка ARCore…",
                "Определяем поддержку дополненной реальности на этом устройстве.",
                primary = null, secondary = null, onBack = onBack, progress = true
            )
            stage == Stage.PERMISSION -> StatusCard(
                Icons.Rounded.PhotoCamera, "Нужен доступ к камере",
                "Камера используется для трекинга пространства и измерения расстояний. Кадры не покидают устройство.",
                primary = "Разрешить камеру" to { permLauncher.launch(Manifest.permission.CAMERA) },
                secondary = "К фото-режиму" to onOpenPhoto, onBack = onBack
            )
            stage == Stage.INSTALL -> StatusCard(
                Icons.Rounded.SystemUpdate, "Установите ARCore",
                "Для AR-измерений нужен сервис «Google Play Services for AR». Нажмите кнопку — откроется Play Market.",
                primary = "Установить ARCore" to {
                    try {
                        when (ArCoreApk.getInstance().requestInstall(activity, true)) {
                            ArCoreApk.InstallStatus.INSTALLED -> stage = Stage.CHECKING
                            ArCoreApk.InstallStatus.INSTALL_REQUESTED -> installRequested = true
                            null -> {}
                        }
                    } catch (e: Exception) { stage = Stage.UNSUPPORTED }
                },
                secondary = "К фото-режиму" to onOpenPhoto, onBack = onBack
            )
            stage == Stage.UNSUPPORTED -> StatusCard(
                Icons.Rounded.DevicesOther, "AR недоступен на этом устройстве",
                "Устройство (или эмулятор) не поддерживает ARCore. Доступен полнофункциональный фото-режим: измерение по эталону на снимке.",
                primary = "Измерить по фото" to onOpenPhoto, secondary = null, onBack = onBack
            )
            else -> {
                val view = remember(viewKey) {
                    GLSurfaceView(context).apply {
                        setEGLContextClientVersion(2)
                        setEGLConfigChooser(8, 8, 8, 8, 16, 0)
                        preserveEGLContextOnPause = true
                        val r = ArCoreRenderer(activity, vm::onFrame, vm::onError)
                        r.showPlanes = grid
                        renderer = r
                        setRenderer(r)
                        renderMode = GLSurfaceView.RENDERMODE_CONTINUOUSLY
                        var downX = 0f; var downY = 0f
                        setOnTouchListener { v, e ->
                            when (e.actionMasked) {
                                android.view.MotionEvent.ACTION_DOWN -> { downX = e.x; downY = e.y }
                                android.view.MotionEvent.ACTION_UP -> {
                                    if (hypot(e.x - downX, e.y - downY) < 24f) r.tap(e.x, e.y)
                                    v.performClick()
                                }
                            }
                            true
                        }
                    }.also { glView = it }
                }
                DisposableEffect(lifecycleOwner, view) {
                    val obs = LifecycleEventObserver { _, e ->
                        when (e) {
                            Lifecycle.Event.ON_RESUME -> { view.onResume(); renderer?.resumeSession() }
                            Lifecycle.Event.ON_PAUSE -> { renderer?.pauseSession(); view.onPause() }
                            else -> {}
                        }
                    }
                    lifecycleOwner.lifecycle.addObserver(obs)
                    onDispose {
                        lifecycleOwner.lifecycle.removeObserver(obs)
                        view.queueEvent { renderer?.closeSession() }
                    }
                }
                LaunchedEffect(grid) { renderer?.showPlanes = grid }

                AndroidView(factory = { view }, modifier = Modifier.fillMaxSize())

                ArOverlay(
                    ui = ui, settings = settings, grid = grid,
                    onBack = onBack,
                    onToggleSound = vm::toggleSound,
                    onToggleTorch = { renderer?.setTorch(!ui.torchOn) },
                    onToggleGrid = { vm.setGrid(!grid) },
                    onCycleUnit = vm::cycleUnit,
                    onPlace = { renderer?.placeCenter() },
                    onReset = { renderer?.reset() },
                    onSave = {
                        scope.launch {
                            val v = glView ?: return@launch
                            val bmp = captureSurface(v)
                            if (bmp == null) { snackbar.showSnackbar("Не удалось снять кадр"); return@launch }
                            val label = vm.save(bmp)
                            snackbar.showSnackbar(if (label != null) "Сохранено: $label" else "Нет измерения для сохранения")
                        }
                    },
                    onShare = {
                        scope.launch {
                            val v = glView ?: return@launch
                            val d = ui.distanceM ?: return@launch
                            val bmp = captureSurface(v)
                            if (bmp == null) { snackbar.showSnackbar("Не удалось снять кадр"); return@launch }
                            val label = MeasureMath.formatWithUnit(d.toDouble(), settings)
                            val annotated = ImageUtils.annotateAr(bmp, label)
                            val f = ImageUtils.cacheFile(context, "share_ar.jpg")
                            FileOutputStream(f).use { annotated.compress(Bitmap.CompressFormat.JPEG, 92, it) }
                            runCatching {
                                context.startActivity(ImageUtils.shareIntent(context, f, "Виртуальная линейка: $label (AR)"))
                            }
                        }
                    },
                    saving = vm.saving
                )
            }
        }
        SnackbarHost(snackbar, Modifier.align(Alignment.BottomCenter).navigationBarsPadding())
    }
}

@Composable
private fun StatusCard(
    icon: ImageVector,
    title: String, text: String,
    primary: Pair<String, () -> Unit>?, secondary: Pair<String, () -> Unit>?,
    onBack: () -> Unit, progress: Boolean = false
) {
    val p = pal()
    Box(Modifier.fillMaxSize().background(p.bg)) {
        GlowBackground(Modifier.fillMaxSize())
        Column(
            Modifier.fillMaxSize().statusBarsPadding().navigationBarsPadding().padding(24.dp),
            verticalArrangement = Arrangement.Center, horizontalAlignment = Alignment.CenterHorizontally
        ) {
            Box(
                Modifier.size(88.dp).clip(CircleShape).background(p.surface2),
                contentAlignment = Alignment.Center
            ) { Icon(icon, null, tint = p.limeText, modifier = Modifier.size(40.dp)) }
            Spacer(Modifier.height(20.dp))
            Text(title, color = p.text, fontWeight = FontWeight.Bold, fontSize = 20.sp, textAlign = TextAlign.Center)
            Spacer(Modifier.height(10.dp))
            Text(text, color = p.dim, fontSize = 14.sp, lineHeight = 21.sp, textAlign = TextAlign.Center)
            if (progress) {
                Spacer(Modifier.height(20.dp))
                CircularProgressIndicator(color = p.lime, modifier = Modifier.size(28.dp), strokeWidth = 3.dp)
            }
            Spacer(Modifier.height(26.dp))
            if (primary != null) {
                Button(
                    onClick = primary.second,
                    colors = ButtonDefaults.buttonColors(containerColor = p.lime, contentColor = p.onLime),
                    shape = RoundedCornerShape(16.dp)
                ) { Text(primary.first, fontWeight = FontWeight.Bold) }
                Spacer(Modifier.height(10.dp))
            }
            if (secondary != null) {
                TextButton(onClick = secondary.second) { Text(secondary.first, color = p.cyan) }
            }
            TextButton(onClick = onBack) { Text("Назад", color = p.dim) }
        }
    }
}

@Composable
private fun ArOverlay(
    ui: ArFrameInfo, settings: AppSettings, grid: Boolean,
    onBack: () -> Unit, onToggleSound: () -> Unit, onToggleTorch: () -> Unit,
    onToggleGrid: () -> Unit, onCycleUnit: () -> Unit,
    onPlace: () -> Unit, onReset: () -> Unit, onSave: () -> Unit, onShare: () -> Unit,
    saving: Boolean
) {
    val p = pal()
    Box(Modifier.fillMaxSize()) {
        Row(
            Modifier.fillMaxWidth().align(Alignment.TopCenter)
                .background(Brush.verticalGradient(listOf(p.scrimTop, Color.Transparent)))
                .statusBarsPadding().padding(horizontal = 8.dp, vertical = 6.dp),
            verticalAlignment = Alignment.CenterVertically
        ) {
            IconButton(onBack) { Icon(Icons.Rounded.ArrowBack, "Назад", tint = Color.White) }
            val dot by animateColorAsState(if (ui.tracking) p.success else p.warning, label = "trk")
            Box(Modifier.size(9.dp).clip(CircleShape).background(dot))
            Spacer(Modifier.width(8.dp))
            Text("AR-линейка", color = Color.White, fontWeight = FontWeight.Bold, fontSize = 15.sp,
                modifier = Modifier.weight(1f))
            IconButton(onToggleSound) {
                Icon(if (settings.sound) Icons.Rounded.VolumeUp else Icons.Rounded.VolumeOff,
                    "Звук", tint = if (settings.sound) p.lime else Color.White.copy(alpha = 0.6f))
            }
            IconButton(onToggleTorch) {
                Icon(if (ui.torchOn) Icons.Rounded.FlashOn else Icons.Rounded.FlashOff,
                    "Вспышка", tint = if (ui.torchOn) p.amber else Color.White.copy(alpha = 0.6f))
            }
            IconButton(onToggleGrid) {
                Icon(if (grid) Icons.Rounded.GridOn else Icons.Rounded.GridOff,
                    "Плоскости", tint = if (grid) p.cyan else Color.White.copy(alpha = 0.6f))
            }
            Box(
                Modifier.clip(RoundedCornerShape(10.dp)).background(Color.White.copy(alpha = 0.14f))
                    .clickable(onClick = onCycleUnit).padding(horizontal = 12.dp, vertical = 8.dp)
            ) { Text(settings.unit.label, color = p.lime, fontWeight = FontWeight.Bold, fontSize = 13.sp) }
        }

        if (ui.hint != null) {
            Box(
                Modifier.align(Alignment.TopCenter).padding(top = 110.dp)
                    .clip(RoundedCornerShape(12.dp)).background(Color.Black.copy(alpha = 0.65f))
                    .padding(horizontal = 14.dp, vertical = 9.dp)
            ) { Text(ui.hint, color = Color.White, fontSize = 12.sp, textAlign = TextAlign.Center) }
        }

        Crosshair(Modifier.align(Alignment.Center), ready = ui.hitReady)

        if (ui.labelVisible && ui.distanceM != null) {
            val label = MeasureMath.formatWithUnit(ui.distanceM.toDouble(), settings)
            Box(
                Modifier.layout { m, c ->
                    val placeable = m.measure(c)
                    layout(placeable.width, placeable.height) {
                        placeable.placeRelative(
                            (ui.labelX - placeable.width / 2f).roundToInt(),
                            (ui.labelY - placeable.height * 1.6f).roundToInt()
                        )
                    }
                }
                    .clip(RoundedCornerShape(10.dp))
                    .background(if (ui.preview) p.amber else p.lime)
                    .padding(horizontal = 10.dp, vertical = 5.dp)
            ) {
                Text(
                    (if (ui.preview) "≈ " else "") + label,
                    color = p.onLime, fontWeight = FontWeight.Bold, fontSize = 13.sp, fontFamily = FontFamily.Monospace
                )
            }
        }

        Column(
            Modifier.fillMaxWidth().align(Alignment.BottomCenter)
                .background(Brush.verticalGradient(listOf(Color.Transparent, p.scrimBottom)))
                .navigationBarsPadding().padding(horizontal = 20.dp, vertical = 14.dp),
            horizontalAlignment = Alignment.CenterHorizontally
        ) {
            Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                PointChip("A", ui.pointCount >= 1, p.lime)
                PointChip("B", ui.pointCount >= 2, p.cyan)
                StatusChip(p.cyan, "плоскостей: ${ui.planeCount}")
            }
            Spacer(Modifier.height(8.dp))
            val value = ui.distanceM?.let { MeasureMath.format(it.toDouble(), settings.unit, settings.precision) } ?: "— —"
            Text(value + " " + settings.unit.label, style = ValueStyle, color = if (ui.preview) p.amber else p.lime)
            TickStrip(Modifier.width(180.dp), color = if (ui.preview) p.amber else p.lime, height = 10)
            Spacer(Modifier.height(12.dp))
            Button(
                onClick = { if (ui.pointCount >= 2) onReset() else onPlace() },
                enabled = ui.tracking && (ui.hitReady || ui.pointCount >= 2),
                colors = ButtonDefaults.buttonColors(containerColor = p.lime, contentColor = p.onLime),
                shape = RoundedCornerShape(18.dp),
                modifier = Modifier.fillMaxWidth().height(56.dp)
            ) {
                Icon(if (ui.pointCount >= 2) Icons.Rounded.RestartAlt else Icons.Rounded.Add, null)
                Spacer(Modifier.width(10.dp))
                Text(
                    when (ui.pointCount) {
                        0 -> "Поставить точку A"
                        1 -> "Поставить точку B"
                        else -> "Новое измерение"
                    },
                    fontWeight = FontWeight.Bold, fontSize = 16.sp
                )
            }
            Spacer(Modifier.height(10.dp))
            Row(horizontalArrangement = Arrangement.spacedBy(10.dp)) {
                OutlinedButton(
                    onClick = onReset, enabled = ui.pointCount > 0,
                    modifier = Modifier.weight(1f), shape = RoundedCornerShape(14.dp),
                    colors = ButtonDefaults.outlinedButtonColors(contentColor = Color.White)
                ) { Icon(Icons.Rounded.RestartAlt, null, Modifier.size(18.dp)); Spacer(Modifier.width(6.dp)); Text("Сброс") }
                OutlinedButton(
                    onClick = onSave, enabled = ui.pointCount == 2 && ui.distanceM != null && !saving,
                    modifier = Modifier.weight(1f), shape = RoundedCornerShape(14.dp),
                    colors = ButtonDefaults.outlinedButtonColors(contentColor = p.lime)
                ) { Icon(Icons.Rounded.Save, null, Modifier.size(18.dp)); Spacer(Modifier.width(6.dp)); Text("Сохранить") }
                OutlinedButton(
                    onClick = onShare, enabled = ui.pointCount == 2 && ui.distanceM != null,
                    modifier = Modifier.weight(1f), shape = RoundedCornerShape(14.dp),
                    colors = ButtonDefaults.outlinedButtonColors(contentColor = p.cyan)
                ) { Icon(Icons.Rounded.Share, null, Modifier.size(18.dp)); Spacer(Modifier.width(6.dp)); Text("Отправить") }
            }
        }
    }
}

@Composable
private fun PointChip(label: String, placed: Boolean, color: Color) {
    Row(
        Modifier.clip(RoundedCornerShape(10.dp))
            .background(if (placed) color.copy(alpha = 0.2f) else Color.White.copy(alpha = 0.08f))
            .padding(horizontal = 12.dp, vertical = 6.dp),
        verticalAlignment = Alignment.CenterVertically
    ) {
        Box(Modifier.size(8.dp).clip(CircleShape).background(if (placed) color else Color.Gray))
        Spacer(Modifier.width(6.dp))
        Text(label, color = if (placed) color else Color.Gray, fontWeight = FontWeight.Bold, fontSize = 13.sp)
    }
}

@Composable
private fun Crosshair(modifier: Modifier, ready: Boolean) {
    val p = pal()
    val tr = rememberInfiniteTransition(label = "ch")
    val pulse by tr.animateFloat(0.85f, 1.1f, infiniteRepeatable(tween(800), RepeatMode.Reverse), label = "p")
    val color by animateColorAsState(if (ready) p.lime else Color.White.copy(alpha = 0.45f), label = "c")
    Canvas(modifier.size(64.dp)) {
        val c = Offset(size.width / 2, size.height / 2)
        val r = size.minDimension / 2 * (if (ready) pulse else 0.9f) * 0.8f
        drawCircle(color, r, c, style = Stroke(2.5f))
        val t = 7.dp.toPx()
        for ((dx, dy) in listOf(1f to 0f, -1f to 0f, 0f to 1f, 0f to -1f)) {
            drawLine(
                color,
                Offset(c.x + dx * (r + 3f), c.y + dy * (r + 3f)),
                Offset(c.x + dx * (r + 3f + t), c.y + dy * (r + 3f + t)), 2.5f
            )
        }
        drawCircle(color, 3.dp.toPx(), c)
    }
}
