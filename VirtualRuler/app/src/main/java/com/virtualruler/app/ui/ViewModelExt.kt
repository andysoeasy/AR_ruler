package com.virtualruler.app.ui

import androidx.lifecycle.ViewModel
import androidx.lifecycle.ViewModelProvider
import androidx.lifecycle.viewmodel.viewModelFactory
import com.virtualruler.app.AppContainer
import com.virtualruler.app.VirtualRulerApp

inline fun <VM : ViewModel> appViewModel(crossinline create: (AppContainer) -> VM): ViewModelProvider.Factory =
    viewModelFactory {
        initializer {
            val app = this[ViewModelProvider.AndroidViewModelFactory.APPLICATION_KEY] as VirtualRulerApp
            create(app.container)
        }
    }
