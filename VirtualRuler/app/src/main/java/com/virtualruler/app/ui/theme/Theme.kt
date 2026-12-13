package com.virtualruler.app.ui.theme

import androidx.compose.foundation.isSystemInDarkTheme
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.TextStyle
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp

/** Палитра «измерительный прибор»: графит + лазерный лайм + янтарь линейки + циан плоскостей. */
data class AppPalette(
    val bg: Color, val surface: Color, val surface2: Color, val outline: Color,
    val text: Color, val dim: Color,
    val lime: Color, val limeText: Color, val onLime: Color,
    val amber: Color, val cyan: Color, val magenta: Color,
    val success: Color, val warning: Color, val danger: Color,
    val scrimTop: Color, val scrimBottom: Color, val dark: Boolean
)

val DarkPalette = AppPalette(
    bg = Color(0xFF0B0E13), surface = Color(0xFF12161D), surface2 = Color(0xFF1B212B),
    outline = Color(0xFF2A3240), text = Color(0xFFF2F5F7), dim = Color(0xFF9AA7B4),
    lime = Color(0xFFC6FF3E), limeText = Color(0xFFC6FF3E), onLime = Color(0xFF101400),
    amber = Color(0xFFFFB300), cyan = Color(0xFF29D3E8), magenta = Color(0xFFFF3D81),
    success = Color(0xFF3DDC84), warning = Color(0xFFFFB300), danger = Color(0xFFFF5252),
    scrimTop = Color(0xE60B0E13), scrimBottom = Color(0xF00B0E13), dark = true
)

val LightPalette = AppPalette(
    bg = Color(0xFFF4F1E9), surface = Color(0xFFFFFFFF), surface2 = Color(0xFFEAE6DA),
    outline = Color(0xFFD8D2C2), text = Color(0xFF14181F), dim = Color(0xFF5A6470),
    lime = Color(0xFFC6FF3E), limeText = Color(0xFF3F6D00), onLime = Color(0xFF101400),
    amber = Color(0xFFB87E00), cyan = Color(0xFF007C91), magenta = Color(0xFFD61F69),
    success = Color(0xFF1B8A4C), warning = Color(0xFFB87E00), danger = Color(0xFFC62828),
    scrimTop = Color(0xE6F4F1E9), scrimBottom = Color(0xF0F4F1E9), dark = false
)

val LocalPalette = staticCompositionLocalOf { DarkPalette }

val ValueStyle = TextStyle(
    fontFamily = FontFamily.Monospace, fontWeight = FontWeight.Bold,
    fontSize = 44.sp, letterSpacing = (-1).sp
)
val MonoSmall = TextStyle(fontFamily = FontFamily.Monospace, fontSize = 12.sp)

private val Shapes = Shapes(
    extraSmall = RoundedCornerShape(8.dp),
    small = RoundedCornerShape(12.dp),
    medium = RoundedCornerShape(16.dp),
    large = RoundedCornerShape(22.dp),
    extraLarge = RoundedCornerShape(28.dp)
)

@Composable
fun VirtualRulerTheme(dark: Boolean, content: @Composable () -> Unit) {
    val p = if (dark) DarkPalette else LightPalette
    val scheme = if (dark) darkColorScheme(
        primary = p.lime, onPrimary = p.onLime,
        secondary = p.amber, tertiary = p.cyan,
        background = p.bg, onBackground = p.text,
        surface = p.surface, onSurface = p.text,
        surfaceVariant = p.surface2, onSurfaceVariant = p.dim,
        outline = p.outline, error = p.danger
    ) else lightColorScheme(
        primary = p.limeText, onPrimary = Color.White,
        secondary = p.amber, tertiary = p.cyan,
        background = p.bg, onBackground = p.text,
        surface = p.surface, onSurface = p.text,
        surfaceVariant = p.surface2, onSurfaceVariant = p.dim,
        outline = p.outline, error = p.danger
    )
    CompositionLocalProvider(LocalPalette provides p) {
        MaterialTheme(colorScheme = scheme, shapes = Shapes, content = content)
    }
}

@Composable fun pal() = LocalPalette.current
