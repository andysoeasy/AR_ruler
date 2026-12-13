package com.virtualruler.app.domain

import androidx.compose.ui.geometry.Offset
import java.util.Locale
import kotlin.math.hypot
import kotlin.math.sqrt

/** Математическая модель из статьи: евклидово расстояние и масштаб по эталону. */
object MeasureMath {

    fun distance3D(ax: Float, ay: Float, az: Float, bx: Float, by: Float, bz: Float): Float {
        val dx = bx - ax; val dy = by - ay; val dz = bz - az
        return sqrt(dx * dx + dy * dy + dz * dz)
    }

    fun distance3D(a: FloatArray, b: FloatArray): Float =
        distance3D(a[0], a[1], a[2], b[0], b[1], b[2])

    fun distancePx(a: Offset, b: Offset): Float = hypot(a.x - b.x, a.y - b.y)

    /** k = L_эт / p_эт ; L_об = k * p_об */
    fun photoMeters(refMeters: Double, refPx: Float, objPx: Float): Double =
        if (refPx > 1e-3f) refMeters * objPx / refPx else 0.0

    fun toUnit(meters: Double, unit: UnitSystem): Double = meters * unit.perMeter

    fun format(meters: Double, unit: UnitSystem, precision: Precision): String =
        String.format(Locale("ru"), "%.${precision.digits}f", toUnit(meters, unit))

    fun formatWithUnit(meters: Double, s: AppSettings): String =
        format(meters, s.unit, s.precision) + " " + s.unit.label
}
