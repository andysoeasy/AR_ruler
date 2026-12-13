package com.virtualruler.app.ui

import androidx.compose.animation.animateColorAsState
import androidx.compose.animation.core.*
import androidx.compose.foundation.Canvas
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.interaction.MutableInteractionSource
import androidx.compose.foundation.interaction.collectIsPressedAsState
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.rounded.ArrowForward
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.graphicsLayer
import androidx.compose.ui.graphics.vector.ImageVector
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.virtualruler.app.ui.theme.MonoSmall
import com.virtualruler.app.ui.theme.pal
import kotlinx.coroutines.delay

/** Фирменная шкала с делениями — подпись каждого экрана и карточки значения. */
@Composable
fun TickStrip(modifier: Modifier = Modifier, color: Color = pal().lime, height: Int = 12) {
    Canvas(modifier.height(height.dp)) {
        val step = 7.dp.toPx()
        var x = 0f; var i = 0
        while (x < size.width) {
            val tall = i % 5 == 0
            drawLine(
                color = color.copy(alpha = if (tall) 0.9f else 0.4f),
                start = Offset(x, size.height),
                end = Offset(x, size.height - (if (tall) size.height else size.height * 0.5f)),
                strokeWidth = if (tall) 2.dp.toPx() else 1.dp.toPx()
            )
            x += step; i++
        }
    }
}

/** Слоистый фон: миллиметровка + мягкие цветные свечения. */
@Composable
fun GlowBackground(modifier: Modifier = Modifier) {
    val p = pal()
    Canvas(modifier.background(p.bg)) {
        val step = 26.dp.toPx()
        val grid = p.text.copy(alpha = 0.035f)
        var x = 0f
        while (x < size.width) { drawLine(grid, Offset(x, 0f), Offset(x, size.height), 1f); x += step }
        var y = 0f
        while (y < size.height) { drawLine(grid, Offset(0f, y), Offset(size.width, y), 1f); y += step }
        drawCircle(
            brush = Brush.radialGradient(listOf(p.lime.copy(alpha = 0.10f), Color.Transparent),
                center = Offset(size.width * 0.9f, size.height * 0.08f), radius = size.width * 0.7f),
            center = Offset(size.width * 0.9f, size.height * 0.08f), radius = size.width * 0.7f
        )
        drawCircle(
            brush = Brush.radialGradient(listOf(p.cyan.copy(alpha = 0.08f), Color.Transparent),
                center = Offset(size.width * 0.05f, size.height * 0.85f), radius = size.width * 0.8f),
            center = Offset(size.width * 0.05f, size.height * 0.85f), radius = size.width * 0.8f
        )
    }
}

@Composable
fun Modifier.stagedEntrance(index: Int): Modifier {
    val anim = remember { Animatable(0f) }
    LaunchedEffect(Unit) { delay(90L * index); anim.animateTo(1f, tween(500, easing = FastOutSlowInEasing)) }
    return this.graphicsLayer {
        alpha = anim.value
        translationY = (1f - anim.value) * 40f
    }
}

@Composable
fun ModeCard(
    title: String, desc: String, icon: ImageVector,
    gradient: List<Color>, onClick: () -> Unit, modifier: Modifier = Modifier
) {
    val p = pal()
    val interaction = remember { MutableInteractionSource() }
    val pressed by interaction.collectIsPressedAsState()
    val scale by animateFloatAsState(if (pressed) 0.97f else 1f, label = "press")
    Box(
        modifier
            .graphicsLayer { scaleX = scale; scaleY = scale }
            .clip(RoundedCornerShape(22.dp))
            .background(Brush.linearGradient(gradient))
            .border(1.dp, Color.White.copy(alpha = 0.16f), RoundedCornerShape(22.dp))
            .clickable(interaction, null, onClick = onClick)
            .padding(20.dp)
    ) {
        Column {
            Box(
                Modifier.size(46.dp).clip(CircleShape).background(Color.Black.copy(alpha = 0.28f)),
                contentAlignment = Alignment.Center
            ) { Icon(icon, null, tint = Color.White, modifier = Modifier.size(26.dp)) }
            Spacer(Modifier.height(14.dp))
            Text(title, color = Color.White, fontWeight = FontWeight.Bold, fontSize = 20.sp)
            Spacer(Modifier.height(4.dp))
            Text(desc, color = Color.White.copy(alpha = 0.85f), fontSize = 13.sp, lineHeight = 18.sp)
        }
        Icon(
            Icons.Rounded.ArrowForward, null, tint = Color.White,
            modifier = Modifier.align(Alignment.TopEnd)
        )
        TickStrip(
            Modifier.align(Alignment.BottomEnd).width(90.dp),
            color = Color.White.copy(alpha = 0.6f), height = 8
        )
    }
}

@Composable
fun SegmentPicker(
    options: List<String>, selected: Int, onSelect: (Int) -> Unit, modifier: Modifier = Modifier
) {
    val p = pal()
    Row(
        modifier.clip(RoundedCornerShape(14.dp)).background(p.surface2).padding(4.dp),
        horizontalArrangement = Arrangement.spacedBy(4.dp)
    ) {
        options.forEachIndexed { i, label ->
            val bg by animateColorAsState(if (i == selected) p.lime else Color.Transparent, label = "seg")
            val fg by animateColorAsState(if (i == selected) p.onLime else p.dim, label = "segFg")
            Box(
                Modifier.weight(1f).clip(RoundedCornerShape(10.dp)).background(bg)
                    .clickable { onSelect(i) }.padding(vertical = 10.dp),
                contentAlignment = Alignment.Center
            ) { Text(label, color = fg, fontWeight = FontWeight.SemiBold, fontSize = 13.sp) }
        }
    }
}

@Composable
fun StatusChip(color: Color, text: String, modifier: Modifier = Modifier) {
    val p = pal()
    Row(
        modifier.clip(RoundedCornerShape(10.dp)).background(p.surface2)
            .border(1.dp, p.outline, RoundedCornerShape(10.dp))
            .padding(horizontal = 10.dp, vertical = 6.dp),
        verticalAlignment = Alignment.CenterVertically
    ) {
        Box(Modifier.size(8.dp).clip(CircleShape).background(color))
        Spacer(Modifier.width(7.dp))
        Text(text, style = MonoSmall, color = p.text)
    }
}

@Composable
fun SectionHeader(title: String, modifier: Modifier = Modifier) {
    val p = pal()
    Column(modifier) {
        Text(
            title.uppercase(), color = p.dim, fontSize = 12.sp,
            fontWeight = FontWeight.Bold, letterSpacing = 2.sp
        )
        Spacer(Modifier.height(6.dp))
        TickStrip(Modifier.width(64.dp), color = p.lime, height = 8)
    }
}

@Composable
fun EmptyState(icon: ImageVector, title: String, text: String, modifier: Modifier = Modifier) {
    val p = pal()
    Column(
        modifier.fillMaxWidth().padding(32.dp),
        horizontalAlignment = Alignment.CenterHorizontally
    ) {
        Box(
            Modifier.size(84.dp).clip(CircleShape).background(p.surface2)
                .border(1.dp, p.outline, CircleShape),
            contentAlignment = Alignment.Center
        ) { Icon(icon, null, tint = p.limeText, modifier = Modifier.size(38.dp)) }
        Spacer(Modifier.height(16.dp))
        Text(title, color = p.text, fontWeight = FontWeight.Bold, fontSize = 17.sp)
        Spacer(Modifier.height(6.dp))
        Text(text, color = p.dim, fontSize = 13.sp, lineHeight = 19.sp,
            textAlign = androidx.compose.ui.text.style.TextAlign.Center)
    }
}

@Composable
fun ConfirmDialog(
    title: String, text: String, confirmLabel: String,
    onConfirm: () -> Unit, onDismiss: () -> Unit
) {
    val p = pal()
    AlertDialog(
        onDismissRequest = onDismiss,
        containerColor = p.surface,
        title = { Text(title, color = p.text, fontWeight = FontWeight.Bold) },
        text = { Text(text, color = p.dim) },
        confirmButton = {
            TextButton(onClick = onConfirm) { Text(confirmLabel, color = p.danger, fontWeight = FontWeight.Bold) }
        },
        dismissButton = { TextButton(onClick = onDismiss) { Text("Отмена", color = p.dim) } }
    )
}

@Composable
fun InfoNote(text: String, modifier: Modifier = Modifier) {
    val p = pal()
    Text(
        text, modifier = modifier.fillMaxWidth(),
        color = p.dim, fontSize = 12.sp, lineHeight = 17.sp
    )
}
