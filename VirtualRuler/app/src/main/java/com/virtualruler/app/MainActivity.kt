package com.virtualruler.app

import android.app.Activity
import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.activity.enableEdgeToEdge
import androidx.compose.foundation.isSystemInDarkTheme
import androidx.compose.runtime.*
import androidx.compose.ui.platform.LocalView
import androidx.core.view.WindowCompat
import androidx.lifecycle.ViewModel
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import androidx.lifecycle.viewModelScope
import androidx.lifecycle.viewmodel.compose.viewModel
import com.virtualruler.app.data.SettingsRepository
import com.virtualruler.app.domain.AppSettings
import com.virtualruler.app.domain.ThemeMode
import com.virtualruler.app.ui.AppNav
import com.virtualruler.app.ui.appViewModel
import com.virtualruler.app.ui.theme.VirtualRulerTheme
import kotlinx.coroutines.flow.SharingStarted
import kotlinx.coroutines.flow.stateIn

class RootViewModel(settingsRepo: SettingsRepository) : ViewModel() {
    val settings = settingsRepo.flow.stateIn(viewModelScope, SharingStarted.Eagerly, AppSettings())
}

class MainActivity : ComponentActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        enableEdgeToEdge()
        setContent {
            val vm: RootViewModel = viewModel(factory = appViewModel { RootViewModel(it.settings) })
            val settings by vm.settings.collectAsStateWithLifecycle()
            val dark = when (settings.theme) {
                ThemeMode.SYSTEM -> isSystemInDarkTheme()
                ThemeMode.LIGHT -> false
                ThemeMode.DARK -> true
            }
            val view = LocalView.current
            SideEffect {
                val window = (view.context as Activity).window
                WindowCompat.getInsetsController(window, view).apply {
                    isAppearanceLightStatusBars = !dark
                    isAppearanceLightNavigationBars = !dark
                }
            }
            VirtualRulerTheme(dark) { AppNav() }
        }
    }
}
