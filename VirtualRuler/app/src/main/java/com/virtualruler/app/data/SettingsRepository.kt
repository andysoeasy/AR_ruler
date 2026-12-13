package com.virtualruler.app.data

import android.content.Context
import androidx.datastore.preferences.core.*
import androidx.datastore.preferences.preferencesDataStoreFile
import com.virtualruler.app.domain.*
import kotlinx.coroutines.flow.Flow
import kotlinx.coroutines.flow.catch
import kotlinx.coroutines.flow.map
import java.io.IOException

class SettingsRepository(context: Context) {

    private val ds = PreferenceDataStoreFactory.create(
        produceFile = { context.preferencesDataStoreFile("settings") }
    )

    private object Keys {
        val UNIT = stringPreferencesKey("unit")
        val PRECISION = stringPreferencesKey("precision")
        val THEME = stringPreferencesKey("theme")
        val GRID = booleanPreferencesKey("grid")
        val SOUND = booleanPreferencesKey("sound")
        val SERVER = stringPreferencesKey("server")
    }

    val flow: Flow<AppSettings> = ds.data
        .catch { if (it is IOException) emit(emptyPreferences()) else throw it }
        .map { p ->
            AppSettings(
                unit = runCatching { UnitSystem.valueOf(p[Keys.UNIT] ?: "CM") }.getOrDefault(UnitSystem.CM),
                precision = runCatching { Precision.valueOf(p[Keys.PRECISION] ?: "ONE") }.getOrDefault(Precision.ONE),
                theme = runCatching { ThemeMode.valueOf(p[Keys.THEME] ?: "SYSTEM") }.getOrDefault(ThemeMode.SYSTEM),
                showGrid = p[Keys.GRID] ?: true,
                sound = p[Keys.SOUND] ?: true,
                serverUrl = p[Keys.SERVER] ?: ""
            )
        }

    suspend fun setUnit(v: UnitSystem) = ds.edit { it[Keys.UNIT] = v.name }
    suspend fun setPrecision(v: Precision) = ds.edit { it[Keys.PRECISION] = v.name }
    suspend fun setTheme(v: ThemeMode) = ds.edit { it[Keys.THEME] = v.name }
    suspend fun setGrid(v: Boolean) = ds.edit { it[Keys.GRID] = v }
    suspend fun setSound(v: Boolean) = ds.edit { it[Keys.SOUND] = v }
    suspend fun setServerUrl(v: String) = ds.edit { it[Keys.SERVER] = v.trim() }
}
