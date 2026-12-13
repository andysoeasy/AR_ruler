package com.virtualruler.app

import android.app.Application
import com.google.gson.Gson
import com.virtualruler.app.data.*
import com.virtualruler.app.util.SoundFeedback
import kotlinx.coroutines.*
import kotlinx.coroutines.flow.collectLatest

class AppContainer(val app: Application) {
    val database: AppDatabase by lazy { AppDatabase.create(app) }
    val settings: SettingsRepository by lazy { SettingsRepository(app) }
    val measurements: MeasurementRepository by lazy { MeasurementRepository(database.dao(), app) }
    val gson: Gson by lazy { Gson() }
    val scope = CoroutineScope(SupervisorJob() + Dispatchers.Default)

    init {
        scope.launch { settings.flow.collectLatest { SoundFeedback.enabled = it.sound } }
        scope.launch(Dispatchers.IO) { runCatching { measurements.cleanupOrphanFiles() } }
    }
}

class VirtualRulerApp : Application() {
    lateinit var container: AppContainer
    override fun onCreate() {
        super.onCreate()
        container = AppContainer(this)
    }
}
