package com.virtualruler.app.ui

import androidx.lifecycle.ViewModel
import androidx.lifecycle.ViewModelProvider
import androidx.lifecycle.viewmodel.CreationExtras
import androidx.lifecycle.viewmodel.InitializerViewModelFactoryBuilder
import com.virtualruler.app.AppContainer
import com.virtualruler.app.VirtualRulerApp
import kotlin.reflect.KClass

/**
 * Фабрика ViewModel, достающая [AppContainer] из Application.
 * Использование: appViewModel { ArViewModel(it.measurements, it.settings) }
 */
@PublishedApi
internal class AppViewModelFactory<VM : ViewModel>(
    private val clazz: KClass<VM>,
    private val create: (AppContainer) -> VM,
) : ViewModelProvider.Factory {
    override fun <T : ViewModel> create(modelClass: Class<T>, extras: CreationExtras): T {
        val app = extras[ViewModelProvider.AndroidViewModelFactory.APPLICATION_KEY] as VirtualRulerApp
        return create(app.container) as T
    }
}

inline fun <reified VM : ViewModel> appViewModel(crossinline create: (AppContainer) -> VM): ViewModelProvider.Factory =
    AppViewModelFactory(VM::class) { create(it) }
