package com.virtualruler.app.domain

enum class UnitSystem(val perMeter: Double, val label: String, val full: String) {
    MM(1000.0, "мм", "Миллиметры"),
    CM(100.0, "см", "Сантиметры"),
    INCH(39.37007874, "дюйм", "Дюймы")
}

enum class Precision(val digits: Int, val label: String) {
    ZERO(0, "0"), ONE(1, "0.0"), TWO(2, "0.00")
}

enum class ThemeMode(val label: String) { SYSTEM("Системная"), LIGHT("Светлая"), DARK("Тёмная") }

enum class MeasureMode(val key: String, val label: String) {
    AR("AR", "AR"), PHOTO("PHOTO", "Фото");
    companion object { fun from(key: String) = entries.firstOrNull { it.key == key } ?: AR }
}

data class Measurement(
    val id: Long,
    val createdAt: Long,
    val mode: MeasureMode,
    val meters: Double,
    val imagePath: String?,
    val note: String,
    val pointsJson: String?
)

data class AppSettings(
    val unit: UnitSystem = UnitSystem.CM,
    val precision: Precision = Precision.ONE,
    val theme: ThemeMode = ThemeMode.SYSTEM,
    val showGrid: Boolean = true,
    val sound: Boolean = true,
    val serverUrl: String = ""
)
