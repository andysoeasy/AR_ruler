package com.virtualruler.app.ui.screens

import androidx.compose.foundation.*
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.rounded.*
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.ImageBitmap
import androidx.compose.ui.graphics.asImageBitmap
import androidx.compose.ui.layout.ContentScale
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.lifecycle.ViewModel
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import androidx.lifecycle.viewModelScope
import androidx.lifecycle.viewmodel.compose.viewModel
import com.bumptech.glide.Glide
import com.google.gson.JsonParser
import com.virtualruler.app.data.MeasurementRepository
import com.virtualruler.app.data.SettingsRepository
import com.virtualruler.app.domain.*
import com.virtualruler.app.ui.*
import com.virtualruler.app.ui.theme.MonoSmall
import com.virtualruler.app.ui.theme.pal
import com.virtualruler.app.util.ImageUtils
import com.virtualruler.app.util.SoundFeedback
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.flow.*
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext
import java.io.File
import java.text.SimpleDateFormat
import java.util.Date
import java.util.Locale

enum class HistoryFilter(val label: String) { ALL("Все"), AR("AR"), PHOTO("Фото") }
enum class HistorySort(val label: String) { NEW("Сначала новые"), OLD("Сначала старые"), BIG("По размеру") }

class HistoryViewModel(
    private val repo: MeasurementRepository,
    settingsRepo: SettingsRepository
) : ViewModel() {
    val settings = settingsRepo.flow.stateIn(viewModelScope, SharingStarted.Eagerly, AppSettings())
    val query = MutableStateFlow("")
    val filter = MutableStateFlow(HistoryFilter.ALL)
    val sort = MutableStateFlow(HistorySort.NEW)
    val selection = MutableStateFlow<Set<Long>>(emptySet())
    private val df = SimpleDateFormat("d MMM yyyy, HH:mm", Locale("ru"))

    data class Ui(val items: List<Measurement> = emptyList(), val total: Int = 0)

    val ui: StateFlow<Ui> =
        combine(repo.items, query, filter, sort, settings) { items, q0, f, s, st ->
            val q = q0.trim().lowercase()
            var list = items.filter { m ->
                (f == HistoryFilter.ALL || m.mode.name == f.name) &&
                    (q.isEmpty() ||
                        MeasureMath.formatWithUnit(m.meters, st).lowercase().contains(q) ||
                        m.note.lowercase().contains(q) ||
                        df.format(Date(m.createdAt)).lowercase().contains(q))
            }
            list = when (s) {
                HistorySort.NEW -> list.sortedByDescending { it.createdAt }
                HistorySort.OLD -> list.sortedBy { it.createdAt }
                HistorySort.BIG -> list.sortedByDescending { it.meters }
            }
            Ui(list, items.size)
        }.stateIn(viewModelScope, SharingStarted.WhileSubscribed(5000), Ui())

    fun toggleSelect(id: Long) {
        selection.value = selection.value.let { if (id in it) it - id else it + id }
    }
    fun clearSelection() { selection.value = emptySet() }

    suspend fun delete(ids: Set<Long>): List<Measurement> {
        val list = ui.value.items.filter { it.id in ids }
        repo.delete(list)
        clearSelection()
        SoundFeedback.remove()
        return list
    }

    suspend fun deleteAll(): List<Measurement> {
        val list = repo.items.first()
        repo.delete(list)
        clearSelection()
        SoundFeedback.remove()
        return list
    }

    suspend fun restore(list: List<Measurement>) = repo.restore(list)
    suspend fun updateNote(m: Measurement, note: String) = repo.updateNote(m, note)
    fun formatDate(ts: Long): String = df.format(Date(ts))
}

@Composable
private fun thumb(path: String?): ImageBitmap? {
    val context = LocalContext.current
    var bmp by remember(path) { mutableStateOf<ImageBitmap?>(null) }
    LaunchedEffect(path) {
        if (path == null) return@LaunchedEffect
        bmp = withContext(Dispatchers.IO) {
            runCatching {
                Glide.with(context.applicationContext).asBitmap().load(path).override(320).submit().get()
            }.getOrNull()?.asImageBitmap()
        }
    }
    return bmp
}

@OptIn(ExperimentalMaterial3Api::class, ExperimentalFoundationApi::class)
@Composable
fun HistoryScreen(onBack: () -> Unit) {
    val vm: HistoryViewModel = viewModel(factory = appViewModel { HistoryViewModel(it.measurements, it.settings) })
    val ui by vm.ui.collectAsStateWithLifecycle()
    val settings by vm.settings.collectAsStateWithLifecycle()
    val query by vm.query.collectAsStateWithLifecycle()
    val filter by vm.filter.collectAsStateWithLifecycle()
    val sort by vm.sort.collectAsStateWithLifecycle()
    val selection by vm.selection.collectAsStateWithLifecycle()
    val p = pal()
    val scope = rememberCoroutineScope()
    val snackbar = remember { SnackbarHostState() }
    val context = LocalContext.current
    var detail by remember { mutableStateOf<Measurement?>(null) }
    var confirmClear by remember { mutableStateOf(false) }
    var sortMenu by remember { mutableStateOf(false) }

    suspend fun deleteWithUndo(ids: Set<Long>) {
        val removed = vm.delete(ids)
        if (removed.isEmpty()) return
        val res = snackbar.showSnackbar(
            if (removed.size == 1) "Замер удалён" else "Удалено: ${removed.size}",
            actionLabel = "Отменить", duration = SnackbarDuration.Long
        )
        if (res == SnackbarResult.ActionPerformed) vm.restore(removed)
    }

    if (confirmClear) {
        ConfirmDialog(
            "Очистить всю историю?", "Будут удалены все ${ui.total} записей. Действие можно отменить сразу после.",
            "Очистить",
            onConfirm = {
                confirmClear = false
                scope.launch {
                    val removed = vm.deleteAll()
                    val res = snackbar.showSnackbar("История очищена", actionLabel = "Отменить", duration = SnackbarDuration.Long)
                    if (res == SnackbarResult.ActionPerformed) vm.restore(removed)
                }
            },
            onDismiss = { confirmClear = false }
        )
    }

    Scaffold(containerColor = p.bg, snackbarHost = { SnackbarHost(snackbar) }) { padding ->
        Column(Modifier.fillMaxSize().padding(padding).statusBarsPadding()) {
            Row(
                Modifier.fillMaxWidth().padding(horizontal = 8.dp, vertical = 4.dp),
                verticalAlignment = Alignment.CenterVertically
            ) {
                if (selection.isNotEmpty()) {
                    IconButton(vm::clearSelection) { Icon(Icons.Rounded.Close, "Снять выделение", tint = p.text) }
                    Text("${selection.size} выбрано", color = p.text, fontWeight = FontWeight.Bold, modifier = Modifier.weight(1f))
                    IconButton(onClick = { scope.launch { deleteWithUndo(selection) } }) {
                        Icon(Icons.Rounded.Delete, "Удалить выбранные", tint = p.danger)
                    }
                } else {
                    IconButton(onBack) { Icon(Icons.Rounded.ArrowBack, "Назад", tint = p.text) }
                    Column(Modifier.weight(1f)) {
                        Text("История измерений", color = p.text, fontWeight = FontWeight.Bold, fontSize = 19.sp)
                        TickStrip(Modifier.width(80.dp), height = 7)
                    }
                    Box {
                        IconButton({ sortMenu = true }) { Icon(Icons.Rounded.Sort, "Сортировка", tint = p.dim) }
                        DropdownMenu(sortMenu, { sortMenu = false }, modifier = Modifier.background(p.surface)) {
                            HistorySort.entries.forEach { s ->
                                DropdownMenuItem(
                                    text = { Text(s.label, color = if (s == sort) p.limeText else p.text) },
                                    onClick = { vm.sort.value = s; sortMenu = false }
                                )
                            }
                        }
                    }
                    IconButton({ confirmClear = true }, enabled = ui.total > 0) {
                        Icon(Icons.Rounded.DeleteSweep, "Очистить всё", tint = if (ui.total > 0) p.danger else p.outline)
                    }
                }
            }
            OutlinedTextField(
                value = query, onValueChange = { vm.query.value = it },
                placeholder = { Text("Поиск: значение, заметка, дата…", color = p.dim, fontSize = 14.sp) },
                leadingIcon = { Icon(Icons.Rounded.Search, null, tint = p.dim) },
                trailingIcon = {
                    if (query.isNotEmpty()) IconButton({ vm.query.value = "" }) { Icon(Icons.Rounded.Close, null, tint = p.dim) }
                },
                singleLine = true,
                shape = RoundedCornerShape(14.dp),
                modifier = Modifier.fillMaxWidth().padding(horizontal = 16.dp)
            )
            Row(
                Modifier.padding(horizontal = 16.dp, vertical = 10.dp),
                horizontalArrangement = Arrangement.spacedBy(8.dp)
            ) {
                HistoryFilter.entries.forEach { f ->
                    FilterChip(
                        selected = filter == f, onClick = { vm.filter.value = f },
                        label = { Text(f.label) },
                        colors = FilterChipDefaults.filterChipColors(
                            selectedContainerColor = p.lime, selectedLabelColor = p.onLime
                        )
                    )
                }
                Spacer(Modifier.weight(1f))
                Text("${ui.items.size} / ${ui.total}", style = MonoSmall, color = p.dim,
                    modifier = Modifier.align(Alignment.CenterVertically))
            }

            if (ui.items.isEmpty()) {
                EmptyState(
                    Icons.Rounded.Straighten,
                    if (ui.total == 0) "Пока нет измерений" else "Ничего не найдено",
                    if (ui.total == 0) "Выполните первое измерение в AR или по фотографии — оно появится здесь."
                    else "Попробуйте изменить запрос или фильтр."
                )
            } else {
                LazyColumn(
                    contentPadding = PaddingValues(start = 16.dp, end = 16.dp, bottom = 24.dp),
                    verticalArrangement = Arrangement.spacedBy(10.dp)
                ) {
                    items(ui.items, key = { it.id }) { m ->
                        val selected = m.id in selection
                        val img = thumb(m.imagePath)
                        var menu by remember { mutableStateOf(false) }
                        Row(
                            Modifier.fillMaxWidth()
                                .clip(RoundedCornerShape(16.dp))
                                .background(if (selected) p.lime.copy(alpha = 0.12f) else p.surface)
                                .border(
                                    if (selected) 2.dp else 1.dp,
                                    if (selected) p.lime else p.outline, RoundedCornerShape(16.dp)
                                )
                                .combinedClickable(
                                    onClick = { if (selection.isNotEmpty()) vm.toggleSelect(m.id) else detail = m },
                                    onLongClick = { vm.toggleSelect(m.id) }
                                )
                                .padding(12.dp),
                            verticalAlignment = Alignment.CenterVertically
                        ) {
                            Box(
                                Modifier.size(64.dp).clip(RoundedCornerShape(12.dp)).background(p.surface2),
                                contentAlignment = Alignment.Center
                            ) {
                                if (img != null) Image(img, null, Modifier.fillMaxSize(), contentScale = ContentScale.Crop)
                                else Icon(
                                    if (m.mode == MeasureMode.AR) Icons.Rounded.ViewInAr else Icons.Rounded.PhotoCamera,
                                    null, tint = p.dim
                                )
                            }
                            Spacer(Modifier.width(12.dp))
                            Column(Modifier.weight(1f)) {
                                Text(
                                    MeasureMath.formatWithUnit(m.meters, settings),
                                    color = p.limeText, fontWeight = FontWeight.Bold, fontSize = 19.sp,
                                    fontFamily = FontFamily.Monospace
                                )
                                Text(vm.formatDate(m.createdAt), color = p.dim, fontSize = 12.sp)
                                if (m.note.isNotBlank()) Text(m.note, color = p.dim, fontSize = 12.sp, maxLines = 1)
                            }
                            StatusChip(if (m.mode == MeasureMode.AR) p.cyan else p.amber, m.mode.label)
                            if (selection.isNotEmpty()) {
                                Checkbox(
                                    checked = selected, onCheckedChange = { vm.toggleSelect(m.id) },
                                    colors = CheckboxDefaults.colors(checkedColor = p.lime, checkmarkColor = p.onLime)
                                )
                            } else {
                                Box {
                                    IconButton({ menu = true }) { Icon(Icons.Rounded.MoreVert, "Ещё", tint = p.dim) }
                                    DropdownMenu(menu, { menu = false }, modifier = Modifier.background(p.surface)) {
                                        DropdownMenuItem(
                                            text = { Text("Открыть", color = p.text) },
                                            onClick = { menu = false; detail = m }
                                        )
                                        DropdownMenuItem(
                                            text = { Text("Поделиться", color = p.text) },
                                            onClick = {
                                                menu = false
                                                val f = m.imagePath?.let(::File)
                                                runCatching {
                                                    context.startActivity(
                                                        ImageUtils.shareIntent(
                                                            context, f,
                                                            "Виртуальная линейка: ${MeasureMath.formatWithUnit(m.meters, settings)} (${m.mode.label})"
                                                        )
                                                    )
                                                }
                                            }
                                        )
                                        DropdownMenuItem(
                                            text = { Text("Удалить", color = p.danger) },
                                            onClick = { menu = false; scope.launch { deleteWithUndo(setOf(m.id)) } }
                                        )
                                    }
                                }
                            }
                        }
                    }
                }
            }
        }
    }

    if (detail != null) {
        val m = detail!!
        val sheetState = rememberModalBottomSheetState(skipPartiallyExpanded = true)
        ModalBottomSheet(
            onDismissRequest = { detail = null },
            sheetState = sheetState, containerColor = p.surface
        ) {
            val img = thumb(m.imagePath)
            var note by remember(m.id) { mutableStateOf(m.note) }
            Column(
                Modifier.fillMaxWidth().verticalScroll(rememberScrollState())
                    .padding(horizontal = 20.dp).navigationBarsPadding()
            ) {
                if (img != null) {
                    Image(
                        img, null,
                        Modifier.fillMaxWidth().heightIn(max = 320.dp).clip(RoundedCornerShape(16.dp)),
                        contentScale = ContentScale.Fit
                    )
                    Spacer(Modifier.height(14.dp))
                }
                Text(
                    MeasureMath.formatWithUnit(m.meters, settings),
                    color = p.limeText, fontWeight = FontWeight.Bold, fontSize = 34.sp, fontFamily = FontFamily.Monospace
                )
                TickStrip(Modifier.width(140.dp), height = 9)
                Spacer(Modifier.height(8.dp))
                Text(vm.formatDate(m.createdAt) + " • режим " + m.mode.label, color = p.dim, fontSize = 13.sp)
                m.pointsJson?.let { json ->
                    Spacer(Modifier.height(10.dp))
                    Text("ИСХОДНЫЕ ДАННЫЕ", color = p.dim, fontSize = 10.sp, letterSpacing = 2.sp, fontWeight = FontWeight.Bold)
                    Spacer(Modifier.height(4.dp))
                    Text(prettyPoints(json), style = MonoSmall, color = p.text, lineHeight = 18.sp)
                }
                Spacer(Modifier.height(14.dp))
                Row(verticalAlignment = Alignment.CenterVertically) {
                    OutlinedTextField(
                        value = note, onValueChange = { note = it },
                        label = { Text("Заметка") }, singleLine = true,
                        modifier = Modifier.weight(1f), shape = RoundedCornerShape(12.dp)
                    )
                    IconButton(onClick = {
                        scope.launch {
                            vm.updateNote(m, note); detail = null
                            snackbar.showSnackbar("Заметка сохранена")
                        }
                    }) { Icon(Icons.Rounded.Check, "Сохранить заметку", tint = p.limeText) }
                }
                Spacer(Modifier.height(12.dp))
                Row(horizontalArrangement = Arrangement.spacedBy(10.dp)) {
                    Button(
                        onClick = {
                            val f = m.imagePath?.let(::File)
                            runCatching {
                                context.startActivity(
                                    ImageUtils.shareIntent(
                                        context, f,
                                        "Виртуальная линейка: ${MeasureMath.formatWithUnit(m.meters, settings)} (${m.mode.label})"
                                    )
                                )
                            }
                        },
                        modifier = Modifier.weight(1f), shape = RoundedCornerShape(14.dp),
                        colors = ButtonDefaults.buttonColors(containerColor = p.lime, contentColor = p.onLime)
                    ) {
                        Icon(Icons.Rounded.Share, null, Modifier.size(18.dp))
                        Spacer(Modifier.width(6.dp)); Text("Поделиться", fontWeight = FontWeight.Bold)
                    }
                    OutlinedButton(
                        onClick = { detail = null; scope.launch { deleteWithUndo(setOf(m.id)) } },
                        modifier = Modifier.weight(1f), shape = RoundedCornerShape(14.dp)
                    ) {
                        Icon(Icons.Rounded.Delete, null, Modifier.size(18.dp), tint = p.danger)
                        Spacer(Modifier.width(6.dp)); Text("Удалить", color = p.danger)
                    }
                }
                Spacer(Modifier.height(24.dp))
            }
        }
    }
}

private fun prettyPoints(json: String): String = runCatching {
    val o = JsonParser.parseString(json).asJsonObject
    fun pt(key: String): String? {
        val a = o.getAsJsonArray(key) ?: return null
        return if (a.size() == 3 && a[0].isJsonPrimitive)
            "(%.3f; %.3f; %.3f) м".format(a[0].asFloat, a[1].asFloat, a[2].asFloat)
        else a.toString()
    }
    buildString {
        pt("a")?.let { append("Точка A: $it\n") }
        pt("b")?.let { append("Точка B: $it\n") }
        if (o.has("refPx")) {
            append("Эталон: ${o.get("refPx").asFloat.toInt()} px = %.2f мм\n".format(o.get("refMeters").asDouble * 1000))
            append("Объект: ${o.get("objPx").asFloat.toInt()} px")
        }
    }.trim().ifEmpty { json }
}.getOrDefault(json)
