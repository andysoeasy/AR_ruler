package com.virtualruler.app.util

import android.media.AudioManager
import android.media.ToneGenerator

/** Короткие instrument-тоны, привязанные к видимым действиям. Без ассетов. */
object SoundFeedback {
    @Volatile var enabled: Boolean = true
    private var gen: ToneGenerator? = null

    private fun play(tone: Int, ms: Int) {
        if (!enabled) return
        try {
            if (gen == null) gen = ToneGenerator(AudioManager.STREAM_MUSIC, 70)
            gen?.startTone(tone, ms)
        } catch (_: Exception) { /* на части устройств тон недоступен — молча пропускаем */ }
    }

    fun tick() = play(ToneGenerator.TONE_PROP_BEEP, 70)          // установка точки
    fun confirm() = play(ToneGenerator.TONE_PROP_ACK, 140)       // сохранение
    fun remove() = play(ToneGenerator.TONE_PROP_BEEP2, 90)       // удаление
}
