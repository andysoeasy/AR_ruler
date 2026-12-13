package com.virtualruler.app.ui.screens

import androidx.compose.foundation.background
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
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.lifecycle.ViewModel
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import androidx.lifecycle.viewModelScope
import androidx.lifecycle.viewmodel.compose.viewModel
import com.virtualruler.app.data.SegmentationRemote
import com.virtualruler.app.data.SettingsRepository
import com.virtualruler.app.domain.*
import com.virtualruler.app.ui.*
import com.virtualruler.app.ui.theme.MonoSmall
import com.virtualruler.app.ui.theme.pal
import com.virtualruler.app.util.SoundFeedback
import kotlinx.coroutines.flow.*
import kotlinx.coroutines.launch

class SettingsViewModel(private val repo: SettingsRepository) : ViewModel() {
    val settings = repo.flow.stateIn(viewModelScope, SharingStarted.Eagerly, AppSettings())

    sealed class Check {
        data object Idle : Check()
        data object Loading : Check()
        data class Ok(val msg: String) : Check()
        data class Err(val msg: String) : Check()
    }

    var check by mutableStateOf<Check>(Check.Idle); private set
    var serverDraft by mutableStateOf<String?>(null)

    fun setUnit(i: Int) = viewModelScope.launch { repo.setUnit(UnitSystem.entries[i]) }
    fun setPrecision(i: Int) = viewModelScope.launch { repo.setPrecision(Precision.entries[i]) }
    fun setTheme(i: Int) = viewModelScope.launch { repo.setTheme(ThemeMode.entries[i]) }
    fun setGrid(v: Boolean) = viewModelScope.launch { repo.setGrid(v) }
    fun setSound(v: Boolean) = viewModelScope.launch {
        repo.setSound(v)
        if (v) { SoundFeedback.enabled = true; SoundFeedback.tick() }
    }
    fun saveServer(url: String) = viewModelScope.launch { repo.setServerUrl(url); check = Check.Idle }

    fun checkServer() {
        val url = serverDraft ?: settings.value.serverUrl
        if (url.isBlank()) { check = Check.Err("Укажите адрес сервера"); return }
        check = Check.Loading
        viewModelScope.launch {
            repo.setServerUrl(url)
            SegmentationRemote.check(url)
                .onSuccess { check = Check.Ok(it) }
                .onFailure { check = Check.Err(it.message ?: "Нет соединения") }
        }
    }
}

@Composable
fun SettingsScreen(onBack: () -> Unit) {
    val vm: SettingsViewModel = viewModel(factory = appViewModel { SettingsViewModel(it.settings) })
    val s by vm.settings.collectAsStateWithLifecycle()
    val p = pal()

    Box(Modifier.fillMaxSize()) {
        GlowBackground(Modifier.fillMaxSize())
        Column(
            Modifier.fillMaxSize().verticalScroll(rememberScrollState())
                .statusBarsPadding().navigationBarsPadding().padding(horizontal = 20.dp),
            verticalArrangement = Arrangement.spacedBy(18.dp)
        ) {
            Row(verticalAlignment = Alignment.CenterVertically) {
                IconButton(onBack) { Icon(Icons.Rounded.ArrowBack, "Назад", tint = p.text) }
                Column {
                    Text("Настройки", color = p.text, fontWeight = FontWeight.Bold, fontSize = 22.sp)
                    TickStrip(Modifier.width(80.dp), height = 8)
                }
            }

            SettingsCard("Единицы измерения") {
                SegmentPicker(UnitSystem.entries.map { it.full }, s.unit.ordinal, vm::setUnit, Modifier.fillMaxWidth())
                Spacer(Modifier.height(8.dp))
                Text("Пример: " + MeasureMath.formatWithUnit(0.8432, s), style = MonoSmall, color = p.limeText)
            }

            SettingsCard("Точность отображения") {
                SegmentPicker(Precision.entries.map { it.label }, s.precision.ordinal, vm::setPrecision, Modifier.fillMaxWidth())
                Spacer(Modifier.height(8.dp))
                InfoNote("Округление влияет только на представление числа и не повышает точность самого измерения.")
            }

            SettingsCard("Отображение") {
                Text("Тема оформления", color = p.dim, fontSize = 13.sp)
                Spacer(Modifier.height(8.dp))
                SegmentPicker(ThemeMode.entries.map { it.label }, s.theme.ordinal, vm::setTheme, Modifier.fillMaxWidth())
                Spacer(Modifier.height(12.dp))
                SwitchRow("Сетка плоскостей в AR по умолчанию", s.showGrid, vm::setGrid)
                SwitchRow("Звуковой отклик (точки, сохранение)", s.sound, vm::setSound)
            }

            SettingsCard("Нейросервер сегментации · бета") {
                InfoNote(
                    "Опционально: свой сервер для автоконтура по фото (см. README, папка server/). " +
                        "Контракт: GET /health, POST /segment (multipart image → PNG-маска). " +
                        "Без сервера фото-режим полностью работает вручную."
                )
                Spacer(Modifier.height(10.dp))
                OutlinedTextField(
                    value = vm.serverDraft ?: s.serverUrl,
                    onValueChange = { vm.serverDraft = it },
                    label = { Text("Адрес, напр. https://xxxx.ngrok-free.app") },
                    singleLine = true, modifier = Modifier.fillMaxWidth(),
                    shape = RoundedCornerShape(12.dp)
                )
                Spacer(Modifier.height(10.dp))
                Button(
                    onClick = vm::checkServer,
                    enabled = vm.check !is SettingsViewModel.Check.Loading,
                    colors = ButtonDefaults.buttonColors(containerColor = p.cyan, contentColor = p.onLime),
                    shape = RoundedCornerShape(12.dp)
                ) {
                    if (vm.check is SettingsViewModel.Check.Loading)
                        CircularProgressIndicator(Modifier.size(16.dp), color = p.onLime, strokeWidth = 2.dp)
                    else Icon(Icons.Rounded.Dns, null, Modifier.size(18.dp))
                    Spacer(Modifier.width(8.dp))
                    Text("Сохранить и проверить", fontWeight = FontWeight.Bold, fontSize = 13.sp)
                }
                Spacer(Modifier.height(8.dp))
                when (val c = vm.check) {
                    is SettingsViewModel.Check.Ok -> StatusChip(p.success, c.msg)
                    is SettingsViewModel.Check.Err -> StatusChip(p.danger, c.msg)
                    else -> if (s.serverUrl.isNotBlank()) StatusChip(p.cyan, "Сохранён: " + s.serverUrl)
                }
            }

            SettingsCard("О приложении") {
                Text("Виртуальная линейка v1.0.0", color = p.text, fontWeight = FontWeight.SemiBold)
                Spacer(Modifier.height(6.dp))
                InfoNote(
                    "Kotlin • Jetpack Compose • ARCore • Room • DataStore • Retrofit • Glide. " +
                        "Архитектура MVVM, слои data / domain / presentation. " +
                        "Инструмент предварительных бытовых измерений; фактическая точность " +
                        "требует экспериментальной проверки по методике MAE / относительной погрешности."
                )
            }
            Spacer(Modifier.height(20.dp))
        }
    }
}

@Composable
private fun SettingsCard(title: String, content: @Composable ColumnScope.() -> Unit) {
    val p = pal()
    Column(
        Modifier.fillMaxWidth().clip(RoundedCornerShape(18.dp)).background(p.surface).padding(16.dp)
    ) {
        SectionHeader(title)
        Spacer(Modifier.height(12.dp))
        content()
    }
}

@Composable
private fun SwitchRow(label: String, value: Boolean, onChange: (Boolean) -> Unit) {
    val p = pal()
    Row(Modifier.fillMaxWidth(), verticalAlignment = Alignment.CenterVertically) {
        Text(label, color = p.text, fontSize = 14.sp, modifier = Modifier.weight(1f))
        Switch(
            checked = value, onCheckedChange = onChange,
            colors = SwitchDefaults.colors(
                checkedThumbColor = p.onLime, checkedTrackColor = p.lime,
                uncheckedThumbColor = p.dim, uncheckedTrackColor = p.surface2
            )
        )
    }
}
