package com.virtualruler.app.ui.screens

import android.app.Application
import androidx.compose.animation.core.*
import androidx.compose.foundation.Canvas
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.rounded.*
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.geometry.CornerRadius
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.TextStyle
import androidx.compose.ui.text.drawText
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.rememberTextMeasurer
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.lifecycle.ViewModel
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import androidx.lifecycle.viewModelScope
import androidx.lifecycle.viewmodel.compose.viewModel
import com.google.ar.core.ArCoreApk
import com.virtualruler.app.data.MeasurementRepository
import com.virtualruler.app.data.SettingsRepository
import com.virtualruler.app.domain.*
import com.virtualruler.app.ui.*
import com.virtualruler.app.ui.theme.MonoSmall
import com.virtualruler.app.ui.theme.pal
import kotlinx.coroutines.delay
import kotlinx.coroutines.flow.*
import kotlinx.coroutines.launch

enum class ArStatus { CHECKING, READY, INSTALL, UNSUPPORTED, UNKNOWN }

class HomeViewModel(
    app: Application,
    repo: MeasurementRepository,
    settingsRepo: SettingsRepository
) : ViewModel() {
    data class Ui(val count: Int = 0, val last: Measurement? = null, val ar: ArStatus = ArStatus.CHECKING)

    private val arStatus = MutableStateFlow(ArStatus.CHECKING)

    val settings = settingsRepo.flow.stateIn(viewModelScope, SharingStarted.WhileSubscribed(5000), AppSettings())

    val ui: StateFlow<Ui> = combine(repo.items, arStatus) { items, ar ->
        Ui(items.size, items.firstOrNull(), ar)
    }.stateIn(viewModelScope, SharingStarted.WhileSubscribed(5000), Ui())

    init {
        viewModelScope.launch {
            repeat(12) {
                val a = ArCoreApk.getInstance().checkAvailability(app)
                val st = when (a) {
                    ArCoreApk.Availability.SUPPORTED_INSTALLED -> ArStatus.READY
                    ArCoreApk.Availability.SUPPORTED_NOT_INSTALLED,
                    ArCoreApk.Availability.SUPPORTED_APK_TOO_OLD -> ArStatus.INSTALL
                    ArCoreApk.Availability.UNSUPPORTED_DEVICE_NOT_CAPABLE -> ArStatus.UNSUPPORTED
                    ArCoreApk.Availability.UNKNOWN_CHECKING -> ArStatus.CHECKING
                    else -> ArStatus.UNKNOWN
                }
                arStatus.value = st
                if (st != ArStatus.CHECKING) return@launch
                delay(350)
            }
        }
    }
}

@Composable
fun HomeScreen(onAr: () -> Unit, onPhoto: () -> Unit, onHistory: () -> Unit, onSettings: () -> Unit) {
    val vm: HomeViewModel = viewModel(factory = appViewModel {
        HomeViewModel(it.app, it.measurements, it.settings)
    })
    val ui by vm.ui.collectAsStateWithLifecycle()
    val settings by vm.settings.collectAsStateWithLifecycle()
    val p = pal()

    Box(Modifier.fillMaxSize()) {
        GlowBackground(Modifier.fillMaxSize())
        Column(
            Modifier.fillMaxSize().verticalScroll(rememberScrollState())
                .statusBarsPadding().navigationBarsPadding()
                .padding(horizontal = 20.dp),
            verticalArrangement = Arrangement.spacedBy(16.dp)
        ) {
            Spacer(Modifier.height(8.dp))
            Row(
                Modifier.fillMaxWidth().stagedEntrance(0),
                verticalAlignment = Alignment.CenterVertically
            ) {
                Column(Modifier.weight(1f)) {
                    Text(
                        "ВИРТУАЛЬНАЯ", color = p.dim, fontSize = 13.sp,
                        fontWeight = FontWeight.Bold, letterSpacing = 4.sp
                    )
                    Text(
                        "ЛИНЕЙКА", color = p.text, fontSize = 34.sp,
                        fontWeight = FontWeight.Black, letterSpacing = 2.sp
                    )
                }
                IconButton(onClick = onSettings) {
                    Icon(Icons.Rounded.Settings, "Настройки", tint = p.dim)
                }
            }
            HeroRuler(Modifier.fillMaxWidth().height(150.dp).stagedEntrance(1), settings)

            val (arColor, arText) = when (ui.ar) {
                ArStatus.READY -> p.success to "ARCore готов"
                ArStatus.INSTALL -> p.warning to "ARCore нужно установить"
                ArStatus.UNSUPPORTED -> p.danger to "AR не поддерживается — доступен фото-режим"
                ArStatus.CHECKING -> p.cyan to "Проверка ARCore…"
                ArStatus.UNKNOWN -> p.dim to "ARCore: статус неизвестен"
            }
            Row(
                Modifier.fillMaxWidth().stagedEntrance(2),
                horizontalArrangement = Arrangement.spacedBy(10.dp)
            ) {
                StatusChip(arColor, arText)
                StatusChip(
                    p.limeText,
                    if (ui.count == 0) "замеров: 0"
                    else "замеров: ${ui.count} • ${ui.last?.let { MeasureMath.formatWithUnit(it.meters, settings) } ?: ""}"
                )
            }

            ModeCard(
                title = "Измерить в AR",
                desc = "Наведите камеру, поставьте две точки — расстояние посчитается в пространстве.",
                icon = Icons.Rounded.ViewInAr,
                gradient = listOf(Color(0xFF2E7D32), Color(0xFF7CB342), Color(0xFF29D3E8)),
                onClick = onAr,
                modifier = Modifier.fillMaxWidth().stagedEntrance(3)
            )
            ModeCard(
                title = "Измерить по фото",
                desc = "Задайте эталон известного размера, разметьте объект кистью и получите длину.",
                icon = Icons.Rounded.PhotoCamera,
                gradient = listOf(Color(0xFFB26A00), Color(0xFFFFB300), Color(0xFFFF3D81)),
                onClick = onPhoto,
                modifier = Modifier.fillMaxWidth().stagedEntrance(4)
            )

            Row(
                Modifier.fillMaxWidth().stagedEntrance(5),
                horizontalArrangement = Arrangement.spacedBy(12.dp)
            ) {
                OutlinedButton(
                    onClick = onHistory, modifier = Modifier.weight(1f),
                    shape = RoundedCornerShape(16.dp)
                ) {
                    Icon(Icons.Rounded.History, null, tint = p.limeText)
                    Spacer(Modifier.width(8.dp))
                    Text("История", color = p.text)
                    if (ui.count > 0) {
                        Spacer(Modifier.width(8.dp))
                        Badge(containerColor = p.lime, contentColor = p.onLime) { Text("${ui.count}") }
                    }
                }
                OutlinedButton(
                    onClick = onSettings, modifier = Modifier.weight(1f),
                    shape = RoundedCornerShape(16.dp)
                ) {
                    Icon(Icons.Rounded.Tune, null, tint = p.limeText)
                    Spacer(Modifier.width(8.dp))
                    Text("Настройки", color = p.text)
                }
            }

            InfoNote(
                "Приложение предназначено для предварительных бытовых измерений и не заменяет " +
                    "поверенные измерительные инструменты. Точность зависит от освещения, текстуры " +
                    "поверхности и стабильности трекинга.",
                modifier = Modifier.stagedEntrance(6)
            )
            Text("v1.0.0 • ARCore • Kotlin/Compose", style = MonoSmall, color = p.dim,
                modifier = Modifier.stagedEntrance(7))
            Spacer(Modifier.height(12.dp))
        }
    }
}

/** Живая линейка: сканирующий лазер и тикающее значение — визитная карточка приложения. */
@Composable
private fun HeroRuler(modifier: Modifier, settings: AppSettings) {
    val p = pal()
    val tm = rememberTextMeasurer()
    val tr = rememberInfiniteTransition(label = "hero")
    val t by tr.animateFloat(
        0f, 1f, infiniteRepeatable(tween(2600, easing = LinearEasing), RepeatMode.Restart), label = "scan"
    )
    val pulse by tr.animateFloat(
        0.6f, 1f, infiniteRepeatable(tween(900), RepeatMode.Reverse), label = "pulse"
    )
    Canvas(modifier.clip(RoundedCornerShape(22.dp))) {
        drawRoundRect(
            brush = Brush.linearGradient(listOf(p.surface, p.surface2)),
            cornerRadius = CornerRadius(22.dp.toPx())
        )
        val cy = size.height * 0.62f
        val left = 24.dp.toPx(); val right = size.width - 24.dp.toPx()
        val step = (right - left) / 40
        for (i in 0..40) {
            val x = left + step * i
            val tall = i % 5 == 0
            drawLine(
                color = if (tall) p.text.copy(alpha = 0.75f) else p.dim.copy(alpha = 0.4f),
                start = Offset(x, cy), end = Offset(x, cy - (if (tall) 22.dp.toPx() else 11.dp.toPx())),
                strokeWidth = if (tall) 2.4f else 1.2f
            )
        }
        drawLine(p.outline, Offset(left, cy), Offset(right, cy), 2f)
        val ax = left + (right - left) * 0.12f
        val bx = left + (right - left) * (0.12f + 0.76f * t)
        drawLine(p.lime.copy(alpha = 0.25f * pulse), Offset(ax, cy + 14.dp.toPx()), Offset(bx, cy + 14.dp.toPx()), 14f)
        drawLine(p.lime, Offset(ax, cy + 14.dp.toPx()), Offset(bx, cy + 14.dp.toPx()), 3.5f)
        for (x in listOf(ax, bx)) {
            drawCircle(p.lime.copy(alpha = 0.3f * pulse), 12.dp.toPx(), Offset(x, cy + 14.dp.toPx()))
            drawCircle(p.lime, 5.dp.toPx(), Offset(x, cy + 14.dp.toPx()))
        }
        val meters = 0.12 + 0.76 * t
        val label = MeasureMath.formatWithUnit(meters, settings)
        val tl = tm.measure(
            label,
            style = TextStyle(
                fontFamily = FontFamily.Monospace,
                fontWeight = FontWeight.Bold, fontSize = 26.sp, color = p.limeText
            )
        )
        drawText(tl, topLeft = Offset(size.width - tl.size.width - 20.dp.toPx(), 16.dp.toPx()))
        val cap = tm.measure(
            "ПРЕДВАРИТЕЛЬНОЕ ИЗМЕРЕНИЕ",
            style = TextStyle(fontSize = 9.sp, letterSpacing = 2.sp, color = p.dim, fontWeight = FontWeight.Bold)
        )
        drawText(cap, topLeft = Offset(20.dp.toPx(), 20.dp.toPx()))
    }
}
