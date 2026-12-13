package com.virtualruler.app.ui

import androidx.compose.animation.*
import androidx.compose.animation.core.tween
import androidx.compose.runtime.Composable
import androidx.navigation.compose.NavHost
import androidx.navigation.compose.composable
import androidx.navigation.compose.rememberNavController
import com.virtualruler.app.ui.screens.HistoryScreen
import com.virtualruler.app.ui.screens.HomeScreen
import com.virtualruler.app.ui.screens.SettingsScreen
import com.virtualruler.app.ui.screens.ar.ArMeasureScreen
import com.virtualruler.app.ui.screens.photo.PhotoMeasureScreen

object Routes {
    const val HOME = "home"; const val AR = "ar"; const val PHOTO = "photo"
    const val HISTORY = "history"; const val SETTINGS = "settings"
}

@Composable
fun AppNav() {
    val nav = rememberNavController()
    NavHost(
        navController = nav,
        startDestination = Routes.HOME,
        enterTransition = { slideInHorizontally(tween(320)) { it / 5 } + fadeIn(tween(320)) },
        exitTransition = { fadeOut(tween(220)) },
        popEnterTransition = { fadeIn(tween(260)) },
        popExitTransition = { slideOutHorizontally(tween(300)) { it / 5 } + fadeOut(tween(300)) }
    ) {
        composable(Routes.HOME) {
            HomeScreen(
                onAr = { nav.navigate(Routes.AR) },
                onPhoto = { nav.navigate(Routes.PHOTO) },
                onHistory = { nav.navigate(Routes.HISTORY) },
                onSettings = { nav.navigate(Routes.SETTINGS) }
            )
        }
        composable(Routes.AR) {
            ArMeasureScreen(onBack = { nav.popBackStack() }, onOpenPhoto = {
                nav.navigate(Routes.PHOTO) { popUpTo(Routes.HOME) }
            })
        }
        composable(Routes.PHOTO) { PhotoMeasureScreen(onBack = { nav.popBackStack() }) }
        composable(Routes.HISTORY) { HistoryScreen(onBack = { nav.popBackStack() }) }
        composable(Routes.SETTINGS) { SettingsScreen(onBack = { nav.popBackStack() }) }
    }
}
