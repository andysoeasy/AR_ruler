"""
Генератор проекта «Виртуальная линейка» (Android, ARCore, Kotlin/Compose).
Создаёт дерево файлов и архив VirtualRuler.zip, готовый к загрузке на GitHub
(Actions соберёт app-debug.apk).

Запуск:  python3 make_project.py
"""
import os
import zipfile
import hashlib

ROOT = "VirtualRuler"
ZIP_NAME = "VirtualRuler.zip"

FILES = {}

FILES["settings.gradle.kts"] = r'''pluginManagement {
    repositories {
        google()
        mavenCentral()
        gradlePluginPortal()
    }
}
dependencyResolutionManagement {
    repositoriesMode.set(RepositoriesMode.FAIL_ON_PROJECT_REPOS)
    repositories {
        google()
        mavenCentral()
    }
}
rootProject.name = "VirtualRuler"
include(":app")
'''

FILES["build.gradle.kts"] = r'''plugins {
    id("com.android.application") version "8.5.2" apply false
    id("org.jetbrains.kotlin.android") version "1.9.24" apply false
    id("com.google.devtools.ksp") version "1.9.24-1.0.20" apply false
}
'''

FILES["gradle.properties"] = r'''org.gradle.jvmargs=-Xmx4096m -Dfile.encoding=UTF-8
org.gradle.parallel=true
org.gradle.caching=true
android.useAndroidX=true
android.nonTransitiveRClass=true
kotlin.code.style=official
'''

FILES[".gitignore"] = r'''.gradle/
build/
app/build/
local.properties
.idea/
*.iml
.DS_Store
'''

FILES[".github/workflows/android.yml"] = r'''name: Android CI — build APK

on:
  push:
    branches: [ "main", "master" ]
  workflow_dispatch:

jobs:
  build:
    runs-on: ubuntu-latest
    steps:
      - name: Checkout
        uses: actions/checkout@v4

      - name: Set up JDK 17
        uses: actions/setup-java@v4
        with:
          distribution: temurin
          java-version: '17'

      - name: Set up Android SDK
        uses: android-actions/setup-android@v3

      - name: Install SDK packages
        run: sdkmanager "platforms;android-34" "build-tools;34.0.0"

      - name: Set up Gradle 8.7
        uses: gradle/actions/setup-gradle@v4
        with:
          gradle-version: '8.7'

      - name: Build debug APK
        run: gradle :app:assembleDebug --no-daemon --stacktrace

      - name: Upload APK
        uses: actions/upload-artifact@v4
        with:
          name: VirtualRuler-APK
          path: app/build/outputs/apk/debug/app-debug.apk
          if-no-files-found: error
'''

FILES["app/build.gradle.kts"] = r'''plugins {
    id("com.android.application")
    id("org.jetbrains.kotlin.android")
    id("com.google.devtools.ksp")
}

android {
    namespace = "com.virtualruler.app"
    compileSdk = 34

    defaultConfig {
        applicationId = "com.virtualruler.app"
        minSdk = 26
        targetSdk = 34
        versionCode = 1
        versionName = "1.0.0"
        vectorDrawables.useSupportLibrary = true
    }

    buildTypes {
        release {
            isMinifyEnabled = false
            proguardFiles(getDefaultProguardFile("proguard-android-optimize.txt"), "proguard-rules.pro")
        }
    }
    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }
    kotlinOptions { jvmTarget = "17" }
    buildFeatures {
        compose = true
        buildConfig = true
    }
    composeOptions { kotlinCompilerExtensionVersion = "1.5.14" }
    packaging {
        resources.excludes += setOf(
            "/META-INF/{AL2.0,LGPL2.1}",
            "META-INF/DEPENDENCIES",
            "META-INF/INDEX.LIST"
        )
    }
}

dependencies {
    val composeBom = platform("androidx.compose:compose-bom:2024.06.00")
    implementation(composeBom)

    implementation("androidx.core:core-ktx:1.13.1")
    implementation("androidx.activity:activity-compose:1.9.0")
    implementation("androidx.compose.ui:ui")
    implementation("androidx.compose.ui:ui-graphics")
    implementation("androidx.compose.foundation:foundation")
    implementation("androidx.compose.material3:material3")
    implementation("androidx.compose.material:material-icons-extended")
    implementation("androidx.navigation:navigation-compose:2.7.7")

    implementation("androidx.lifecycle:lifecycle-runtime-compose:2.8.2")
    implementation("androidx.lifecycle:lifecycle-viewmodel-compose:2.8.2")

    implementation("androidx.room:room-runtime:2.6.1")
    implementation("androidx.room:room-ktx:2.6.1")
    ksp("androidx.room:room-compiler:2.6.1")

    implementation("androidx.datastore:datastore-preferences:1.1.1")
    implementation("org.jetbrains.kotlinx:kotlinx-coroutines-android:1.8.1")

    implementation("com.google.ar:core:1.45.0")

    implementation("com.github.bumptech.glide:glide:4.16.0")
    implementation("androidx.exifinterface:exifinterface:1.3.7")

    implementation("com.squareup.retrofit2:retrofit:2.11.0")
    implementation("com.squareup.retrofit2:converter-gson:2.11.0")
    implementation("com.squareup.okhttp3:okhttp:4.12.0")
}
'''

FILES["app/proguard-rules.pro"] = r'''-keep class com.google.ar.** { *; }
-keep class com.google.gson.** { *; }
'''

FILES["app/src/main/AndroidManifest.xml"] = r'''<?xml version="1.0" encoding="utf-8"?>
<manifest xmlns:android="http://schemas.android.com/apk/res/android">

    <uses-permission android:name="android.permission.CAMERA" />
    <uses-permission android:name="android.permission.INTERNET" />

    <uses-feature android:name="android.hardware.camera" android:required="false" />
    <uses-feature android:name="android.hardware.camera.ar" android:required="false" />

    <application
        android:name=".VirtualRulerApp"
        android:allowBackup="true"
        android:icon="@mipmap/ic_launcher"
        android:roundIcon="@mipmap/ic_launcher"
        android:label="@string/app_name"
        android:supportsRtl="true"
        android:theme="@style/Theme.VirtualRuler">

        <!-- optional: фото-режим работает и на устройствах без ARCore -->
        <meta-data android:name="com.google.ar.core" android:value="optional" />

        <activity
            android:name=".MainActivity"
            android:exported="true"
            android:screenOrientation="portrait"
            android:configChanges="orientation|screenSize|screenLayout|keyboardHidden">
            <intent-filter>
                <action android:name="android.intent.action.MAIN" />
                <category android:name="android.intent.category.LAUNCHER" />
            </intent-filter>
        </activity>

        <provider
            android:name="androidx.core.content.FileProvider"
            android:authorities="${applicationId}.fileprovider"
            android:exported="false"
            android:grantUriPermissions="true">
            <meta-data
                android:name="android.support.FILE_PROVIDER_PATHS"
                android:resource="@xml/file_paths" />
        </provider>
    </application>
</manifest>
'''

FILES["app/src/main/res/values/strings.xml"] = r'''<resources>
    <string name="app_name">Виртуальная линейка</string>
</resources>
'''

FILES["app/src/main/res/values/themes.xml"] = r'''<resources>
    <style name="Theme.VirtualRuler" parent="android:Theme.Material.NoActionBar">
        <item name="android:windowBackground">#0B0E13</item>
        <item name="android:statusBarColor">@android:color/transparent</item>
        <item name="android:navigationBarColor">@android:color/transparent</item>
        <item name="android:windowLightStatusBar">false</item>
    </style>
</resources>
'''

FILES["app/src/main/res/values/ic_launcher_background.xml"] = r'''<resources>
    <color name="ic_launcher_background">#0B0E13</color>
</resources>
'''

FILES["app/src/main/res/drawable/ic_launcher_foreground.xml"] = r'''<vector xmlns:android="http://schemas.android.com/apk/res/android"
    android:width="108dp" android:height="108dp"
    android:viewportWidth="108" android:viewportHeight="108">
    <group android:rotation="-30" android:pivotX="54" android:pivotY="54">
        <path android:pathData="M22,44 h64 a4,4 0 0 1 4,4 v12 a4,4 0 0 1 -4,4 h-64 a4,4 0 0 1 -4,-4 v-12 a4,4 0 0 1 4,-4 z"
            android:fillColor="#C6FF3E"/>
        <path android:pathData="M28,44 v8 M36,44 v5 M44,44 v8 M52,44 v5 M60,44 v8 M68,44 v5 M76,44 v8"
            android:strokeColor="#0B0E13" android:strokeWidth="2.4"/>
        <path android:pathData="M20,70 h68" android:strokeColor="#FFB300" android:strokeWidth="3"/>
        <path android:pathData="M20,66 v8 M88,66 v8" android:strokeColor="#FFB300" android:strokeWidth="3"/>
    </group>
</vector>
'''

FILES["app/src/main/res/mipmap-anydpi-v26/ic_launcher.xml"] = r'''<adaptive-icon xmlns:android="http://schemas.android.com/apk/res/android">
    <background android:drawable="@color/ic_launcher_background" />
    <foreground android:drawable="@drawable/ic_launcher_foreground" />
    <monochrome android:drawable="@drawable/ic_launcher_foreground" />
</adaptive-icon>
'''

FILES["app/src/main/res/xml/file_paths.xml"] = r'''<paths>
    <files-path name="measurements" path="measurements/" />
    <cache-path name="cache" path="." />
</paths>
'''

K = "app/src/main/java/com/virtualruler/app/"

FILES[K + "VirtualRulerApp.kt"] = r'''package com.virtualruler.app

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
'''

FILES[K + "MainActivity.kt"] = r'''package com.virtualruler.app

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
'''

FILES[K + "domain/Models.kt"] = r'''package com.virtualruler.app.domain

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
'''

FILES[K + "domain/MeasureMath.kt"] = r'''package com.virtualruler.app.domain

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
'''

FILES[K + "data/Database.kt"] = r'''package com.virtualruler.app.data

import android.content.Context
import androidx.room.*
import kotlinx.coroutines.flow.Flow

@Entity(tableName = "measurements")
data class MeasurementEntity(
    @PrimaryKey(autoGenerate = true) val id: Long = 0,
    val createdAt: Long,
    val mode: String,
    val valueMeters: Double,
    val imagePath: String?,
    val note: String = "",
    val pointsJson: String? = null
)

@Dao
interface MeasurementDao {
    @Query("SELECT * FROM measurements ORDER BY createdAt DESC")
    fun observeAll(): Flow<List<MeasurementEntity>>

    @Query("SELECT * FROM measurements")
    suspend fun getAll(): List<MeasurementEntity>

    @Insert(onConflict = OnConflictStrategy.REPLACE)
    suspend fun insert(e: MeasurementEntity): Long

    @Insert(onConflict = OnConflictStrategy.REPLACE)
    suspend fun insertAll(list: List<MeasurementEntity>)

    @Update
    suspend fun update(e: MeasurementEntity)

    @Delete
    suspend fun deleteAll(list: List<MeasurementEntity>)
}

@Database(entities = [MeasurementEntity::class], version = 1, exportSchema = false)
abstract class AppDatabase : RoomDatabase() {
    abstract fun dao(): MeasurementDao

    companion object {
        fun create(context: Context): AppDatabase =
            Room.databaseBuilder(context, AppDatabase::class.java, "virtual_ruler.db").build()
    }
}
'''

FILES[K + "data/SettingsRepository.kt"] = r'''package com.virtualruler.app.data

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
'''

FILES[K + "data/MeasurementRepository.kt"] = r'''package com.virtualruler.app.data

import android.content.Context
import android.graphics.Bitmap
import com.virtualruler.app.domain.MeasureMode
import com.virtualruler.app.domain.Measurement
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.flow.Flow
import kotlinx.coroutines.flow.map
import kotlinx.coroutines.withContext
import java.io.File
import java.io.FileOutputStream

class MeasurementRepository(
    private val dao: MeasurementDao,
    private val context: Context
) {
    private fun dir(): File = File(context.filesDir, "measurements").apply { mkdirs() }

    val items: Flow<List<Measurement>> = dao.observeAll().map { list ->
        list.map {
            Measurement(it.id, it.createdAt, MeasureMode.from(it.mode), it.valueMeters, it.imagePath, it.note, it.pointsJson)
        }
    }

    suspend fun save(
        mode: MeasureMode,
        meters: Double,
        bitmap: Bitmap?,
        note: String,
        pointsJson: String?
    ): Measurement? = withContext(Dispatchers.IO) {
        var path: String? = null
        if (bitmap != null) {
            val f = File(dir(), "IMG_${System.currentTimeMillis()}.jpg")
            runCatching {
                FileOutputStream(f).use { bitmap.compress(Bitmap.CompressFormat.JPEG, 92, it) }
                path = f.absolutePath
            }
        }
        val e = MeasurementEntity(
            createdAt = System.currentTimeMillis(),
            mode = mode.key, valueMeters = meters, imagePath = path,
            note = note, pointsJson = pointsJson
        )
        val id = dao.insert(e)
        e.copy(id = id).let {
            Measurement(it.id, it.createdAt, mode, it.valueMeters, it.imagePath, it.note, it.pointsJson)
        }
    }

    /** Мягкое удаление: файлы остаются для Undo, чистятся при следующем запуске. */
    suspend fun delete(list: List<Measurement>) = withContext(Dispatchers.IO) {
        dao.deleteAll(list.map { it.toEntity() })
    }

    suspend fun restore(list: List<Measurement>) = withContext(Dispatchers.IO) {
        dao.insertAll(list.map { it.toEntity() })
    }

    suspend fun updateNote(m: Measurement, note: String) = withContext(Dispatchers.IO) {
        dao.update(m.toEntity().copy(note = note))
    }

    suspend fun cleanupOrphanFiles() = withContext(Dispatchers.IO) {
        val known = dao.getAll().mapNotNull { it.imagePath }.toSet()
        dir().listFiles()?.forEach { f -> if (f.absolutePath !in known) f.delete() }
    }

    private fun Measurement.toEntity() = MeasurementEntity(
        id = id, createdAt = createdAt, mode = mode.key,
        valueMeters = meters, imagePath = imagePath, note = note, pointsJson = pointsJson
    )
}
'''

FILES[K + "data/SegmentationRemote.kt"] = r'''package com.virtualruler.app.data

import android.graphics.Bitmap
import android.graphics.BitmapFactory
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext
import okhttp3.MediaType.Companion.toMediaType
import okhttp3.MultipartBody
import okhttp3.OkHttpClient
import okhttp3.RequestBody.Companion.toRequestBody
import retrofit2.Response
import retrofit2.Retrofit
import retrofit2.converter.gson.GsonConverterFactory
import retrofit2.http.GET
import retrofit2.http.Multipart
import retrofit2.http.POST
import retrofit2.http.Part
import java.util.concurrent.TimeUnit

data class HealthDto(val status: String? = "ok")

interface SegmentationApi {
    @GET("health") suspend fun health(): Response<HealthDto>
    @Multipart @POST("segment")
    suspend fun segment(@Part image: MultipartBody.Part): Response<okhttp3.ResponseBody>
}

/** Опциональный нейросервер (направление развития из статьи). Всё работает и без него. */
object SegmentationRemote {

    private fun normalize(url: String): String {
        var u = url.trim()
        if (!u.startsWith("http://") && !u.startsWith("https://")) u = "http://$u"
        if (!u.endsWith("/")) u += "/"
        return u
    }

    private fun api(baseUrl: String): SegmentationApi = Retrofit.Builder()
        .baseUrl(normalize(baseUrl))
        .client(
            OkHttpClient.Builder()
                .connectTimeout(8, TimeUnit.SECONDS)
                .callTimeout(60, TimeUnit.SECONDS)
                .build()
        )
        .addConverterFactory(GsonConverterFactory.create())
        .build()
        .create(SegmentationApi::class.java)

    suspend fun check(url: String): Result<String> = withContext(Dispatchers.IO) {
        runCatching {
            val r = api(url).health()
            if (r.isSuccessful) "Сервер доступен: ${r.body()?.status ?: "ok"}"
            else error("HTTP ${r.code()}")
        }
    }

    suspend fun segment(url: String, jpeg: ByteArray): Result<Bitmap> = withContext(Dispatchers.IO) {
        runCatching {
            val part = MultipartBody.Part.createFormData(
                "image", "image.jpg", jpeg.toRequestBody("image/jpeg".toMediaType())
            )
            val r = api(url).segment(part)
            if (!r.isSuccessful) error("HTTP ${r.code()}")
            val bytes = r.body()?.bytes() ?: error("Пустой ответ")
            BitmapFactory.decodeByteArray(bytes, 0, bytes.size) ?: error("Ответ не является PNG-маской")
        }
    }
}
'''

FILES[K + "util/SoundFeedback.kt"] = r'''package com.virtualruler.app.util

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
'''

FILES[K + "util/ImageUtils.kt"] = r'''package com.virtualruler.app.util

import android.content.Context
import android.content.Intent
import android.graphics.*
import android.net.Uri
import androidx.core.content.FileProvider
import androidx.exifinterface.media.ExifInterface
import com.virtualruler.app.ui.screens.photo.Stroke
import java.io.File
import java.io.FileOutputStream

object ImageUtils {

    fun decode(context: Context, uri: Uri, maxDim: Int = 2048): Bitmap? {
        return runCatching {
            val bounds = BitmapFactory.Options().apply { inJustDecodeBounds = true }
            context.contentResolver.openInputStream(uri)?.use {
                BitmapFactory.decodeStream(it, null, bounds)
            }
            var sample = 1
            while (bounds.outWidth / sample > maxDim || bounds.outHeight / sample > maxDim) sample *= 2
            val opts = BitmapFactory.Options().apply { inSampleSize = sample }
            var bmp = context.contentResolver.openInputStream(uri)?.use {
                BitmapFactory.decodeStream(it, null, opts)
            } ?: return null
            val exif = context.contentResolver.openInputStream(uri)?.use { ExifInterface(it) }
            val degrees = when (exif?.getAttributeInt(ExifInterface.TAG_ORIENTATION, ExifInterface.ORIENTATION_NORMAL)) {
                ExifInterface.ORIENTATION_ROTATE_90 -> 90f
                ExifInterface.ORIENTATION_ROTATE_180 -> 180f
                ExifInterface.ORIENTATION_ROTATE_270 -> 270f
                else -> 0f
            }
            if (degrees != 0f) {
                val m = Matrix().apply { postRotate(degrees) }
                val rotated = Bitmap.createBitmap(bmp, 0, 0, bmp.width, bmp.height, m, true)
                if (rotated != bmp) bmp.recycle()
                bmp = rotated
            }
            bmp
        }.getOrNull()
    }

    fun saveJpeg(context: Context, bitmap: Bitmap, name: String): File? = runCatching {
        val dir = File(context.filesDir, "measurements").apply { mkdirs() }
        val f = File(dir, name)
        FileOutputStream(f).use { bitmap.compress(Bitmap.CompressFormat.JPEG, 92, it) }
        f
    }.getOrNull()

    fun cacheFile(context: Context, name: String): File = File(context.cacheDir, name)

    fun shareIntent(context: Context, file: File?, text: String): Intent {
        val send = Intent(Intent.ACTION_SEND).putExtra(Intent.EXTRA_TEXT, text)
        if (file != null && file.exists()) {
            val uri = FileProvider.getUriForFile(context, "${context.packageName}.fileprovider", file)
            send.setDataAndType(uri, "image/jpeg")
                .putExtra(Intent.EXTRA_STREAM, uri)
                .addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION)
        } else send.type = "text/plain"
        return Intent.createChooser(send, "Поделиться измерением")
    }

    private fun chipPaint() = Paint(Paint.ANTI_ALIAS_FLAG).apply {
        color = Color.argb(225, 11, 14, 19)
    }

    private fun textPaint(size: Float, color: Int) = Paint(Paint.ANTI_ALIAS_FLAG).apply {
        typeface = Typeface.create(Typeface.MONOSPACE, Typeface.BOLD)
        textSize = size
        this.color = color
    }

    /** Брендирует AR-скриншот: чип со значением + фирменная шкала. */
    fun annotateAr(src: Bitmap, label: String): Bitmap {
        val out = src.copy(Bitmap.Config.ARGB_8888, true)
        val c = Canvas(out)
        val w = out.width.toFloat(); val h = out.height.toFloat()
        val ts = w * 0.07f
        val tp = textPaint(ts, Color.parseColor("#C6FF3E"))
        val tw = tp.measureText(label)
        val pad = w * 0.035f
        val rect = RectF(w / 2 - tw / 2 - pad, h - ts - pad * 3.4f, w / 2 + tw / 2 + pad, h - pad * 1.4f)
        c.drawRoundRect(rect, pad, pad, chipPaint())
        c.drawText(label, w / 2 - tw / 2, h - pad * 2.2f, tp)
        val tick = Paint(Paint.ANTI_ALIAS_FLAG).apply {
            color = Color.parseColor("#C6FF3E"); strokeWidth = w * 0.004f
        }
        var x = rect.left + pad
        var i = 0
        while (x < rect.right - pad) {
            val tall = if (i % 5 == 0) ts * 0.22f else ts * 0.12f
            c.drawLine(x, rect.top + pad * 0.35f, x, rect.top + pad * 0.35f + tall, tick)
            x += w * 0.018f; i++
        }
        return out
    }

    /** Полный композит фото-измерения: база + маска + разметка + сегменты + подписи. */
    fun renderPhotoComposite(
        base: Bitmap,
        mask: Bitmap?,
        strokes: List<Stroke>,
        refPts: List<PointF>,
        objPts: List<PointF>,
        refLabel: String?,
        objLabel: String?
    ): Bitmap {
        val out = base.copy(Bitmap.Config.ARGB_8888, true)
        val c = Canvas(out)
        val minDim = minOf(out.width, out.height).toFloat()
        if (mask != null) c.drawBitmap(mask, null, Rect(0, 0, out.width, out.height), null)
        for (s in strokes) drawStroke(c, s, minDim)
        if (refPts.size == 2) drawSegment(c, refPts[0], refPts[1], Color.parseColor("#FFB300"), minDim, refLabel, dashed = true)
        if (objPts.size == 2) drawSegment(c, objPts[0], objPts[1], Color.parseColor("#C6FF3E"), minDim, objLabel, dashed = false)
        return out
    }

    fun drawStroke(c: Canvas, s: Stroke, minDim: Float) {
        if (s.points.isEmpty()) return
        val p = Paint(Paint.ANTI_ALIAS_FLAG).apply {
            style = Paint.Style.STROKE
            strokeCap = Paint.Cap.ROUND
            strokeJoin = Paint.Join.ROUND
            strokeWidth = s.widthRel * minDim
            color = s.color
            if (s.erase) xfermode = PorterDuffXfermode(PorterDuff.Mode.CLEAR)
        }
        if (s.points.size == 1) {
            val pt = s.points[0]
            val dot = Paint(p).apply { style = Paint.Style.FILL }
            c.drawCircle(pt.x, pt.y, p.strokeWidth / 2, dot)
            return
        }
        val path = Path().apply {
            moveTo(s.points[0].x, s.points[0].y)
            for (i in 1 until s.points.size) lineTo(s.points[i].x, s.points[i].y)
        }
        c.drawPath(path, p)
    }

    private fun drawSegment(
        c: Canvas, a: PointF, b: PointF, color: Int, minDim: Float, label: String?, dashed: Boolean
    ) {
        val line = Paint(Paint.ANTI_ALIAS_FLAG).apply {
            this.color = color
            strokeWidth = minDim * 0.006f
            style = Paint.Style.STROKE
            strokeCap = Paint.Cap.ROUND
            if (dashed) pathEffect = DashPathEffect(floatArrayOf(minDim * 0.02f, minDim * 0.014f), 0f)
        }
        c.drawLine(a.x, a.y, b.x, b.y, line)
        val dot = Paint(Paint.ANTI_ALIAS_FLAG).apply { this.color = color }
        val rim = Paint(Paint.ANTI_ALIAS_FLAG).apply { this.color = Color.WHITE }
        for (p in listOf(a, b)) {
            c.drawCircle(p.x, p.y, minDim * 0.014f, rim)
            c.drawCircle(p.x, p.y, minDim * 0.010f, dot)
        }
        if (label != null) {
            val ts = minDim * 0.045f
            val tp = textPaint(ts, color)
            val tw = tp.measureText(label)
            val pad = ts * 0.5f
            var cx = (a.x + b.x) / 2 - tw / 2 - pad
            var cy = (a.y + b.y) / 2 - ts - pad * 2.6f
            cx = cx.coerceIn(pad, c.width - tw - pad * 3)
            cy = cy.coerceIn(pad, c.height - ts - pad * 3)
            c.drawRoundRect(
                RectF(cx, cy, cx + tw + pad * 2, cy + ts + pad * 1.6f),
                pad, pad, chipPaint()
            )
            c.drawText(label, cx + pad, cy + pad * 0.8f + ts, tp)
        }
    }
}
'''

FILES[K + "ui/theme/Theme.kt"] = r'''package com.virtualruler.app.ui.theme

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
'''

FILES[K + "ui/Components.kt"] = r'''package com.virtualruler.app.ui

import androidx.compose.animation.animateColorAsState
import androidx.compose.animation.core.*
import androidx.compose.foundation.Canvas
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.interaction.MutableInteractionSource
import androidx.compose.foundation.interaction.collectIsPressedAsState
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.rounded.ArrowForward
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.graphicsLayer
import androidx.compose.ui.graphics.vector.ImageVector
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.virtualruler.app.ui.theme.MonoSmall
import com.virtualruler.app.ui.theme.pal
import kotlinx.coroutines.delay

/** Фирменная шкала с делениями — подпись каждого экрана и карточки значения. */
@Composable
fun TickStrip(modifier: Modifier = Modifier, color: Color = pal().lime, height: Int = 12) {
    Canvas(modifier.height(height.dp)) {
        val step = 7.dp.toPx()
        var x = 0f; var i = 0
        while (x < size.width) {
            val tall = i % 5 == 0
            drawLine(
                color = color.copy(alpha = if (tall) 0.9f else 0.4f),
                start = Offset(x, size.height),
                end = Offset(x, size.height - (if (tall) size.height else size.height * 0.5f)),
                strokeWidth = if (tall) 2.dp.toPx() else 1.dp.toPx()
            )
            x += step; i++
        }
    }
}

/** Слоистый фон: миллиметровка + мягкие цветные свечения. */
@Composable
fun GlowBackground(modifier: Modifier = Modifier) {
    val p = pal()
    Canvas(modifier.background(p.bg)) {
        val step = 26.dp.toPx()
        val grid = p.text.copy(alpha = 0.035f)
        var x = 0f
        while (x < size.width) { drawLine(grid, Offset(x, 0f), Offset(x, size.height), 1f); x += step }
        var y = 0f
        while (y < size.height) { drawLine(grid, Offset(0f, y), Offset(size.width, y), 1f); y += step }
        drawCircle(
            brush = Brush.radialGradient(listOf(p.lime.copy(alpha = 0.10f), Color.Transparent),
                center = Offset(size.width * 0.9f, size.height * 0.08f), radius = size.width * 0.7f),
            center = Offset(size.width * 0.9f, size.height * 0.08f), radius = size.width * 0.7f
        )
        drawCircle(
            brush = Brush.radialGradient(listOf(p.cyan.copy(alpha = 0.08f), Color.Transparent),
                center = Offset(size.width * 0.05f, size.height * 0.85f), radius = size.width * 0.8f),
            center = Offset(size.width * 0.05f, size.height * 0.85f), radius = size.width * 0.8f
        )
    }
}

@Composable
fun Modifier.stagedEntrance(index: Int): Modifier {
    val anim = remember { Animatable(0f) }
    LaunchedEffect(Unit) { delay(90L * index); anim.animateTo(1f, tween(500, easing = FastOutSlowInEasing)) }
    return this.graphicsLayer {
        alpha = anim.value
        translationY = (1f - anim.value) * 40f
    }
}

@Composable
fun ModeCard(
    title: String, desc: String, icon: ImageVector,
    gradient: List<Color>, onClick: () -> Unit, modifier: Modifier = Modifier
) {
    val p = pal()
    val interaction = remember { MutableInteractionSource() }
    val pressed by interaction.collectIsPressedAsState()
    val scale by animateFloatAsState(if (pressed) 0.97f else 1f, label = "press")
    Box(
        modifier
            .graphicsLayer { scaleX = scale; scaleY = scale }
            .clip(RoundedCornerShape(22.dp))
            .background(Brush.linearGradient(gradient))
            .border(1.dp, Color.White.copy(alpha = 0.16f), RoundedCornerShape(22.dp))
            .clickable(interaction, null, onClick = onClick)
            .padding(20.dp)
    ) {
        Column {
            Box(
                Modifier.size(46.dp).clip(CircleShape).background(Color.Black.copy(alpha = 0.28f)),
                contentAlignment = Alignment.Center
            ) { Icon(icon, null, tint = Color.White, modifier = Modifier.size(26.dp)) }
            Spacer(Modifier.height(14.dp))
            Text(title, color = Color.White, fontWeight = FontWeight.Bold, fontSize = 20.sp)
            Spacer(Modifier.height(4.dp))
            Text(desc, color = Color.White.copy(alpha = 0.85f), fontSize = 13.sp, lineHeight = 18.sp)
        }
        Icon(
            Icons.Rounded.ArrowForward, null, tint = Color.White,
            modifier = Modifier.align(Alignment.TopEnd)
        )
        TickStrip(
            Modifier.align(Alignment.BottomEnd).width(90.dp),
            color = Color.White.copy(alpha = 0.6f), height = 8
        )
    }
}

@Composable
fun SegmentPicker(
    options: List<String>, selected: Int, onSelect: (Int) -> Unit, modifier: Modifier = Modifier
) {
    val p = pal()
    Row(
        modifier.clip(RoundedCornerShape(14.dp)).background(p.surface2).padding(4.dp),
        horizontalArrangement = Arrangement.spacedBy(4.dp)
    ) {
        options.forEachIndexed { i, label ->
            val bg by animateColorAsState(if (i == selected) p.lime else Color.Transparent, label = "seg")
            val fg by animateColorAsState(if (i == selected) p.onLime else p.dim, label = "segFg")
            Box(
                Modifier.weight(1f).clip(RoundedCornerShape(10.dp)).background(bg)
                    .clickable { onSelect(i) }.padding(vertical = 10.dp),
                contentAlignment = Alignment.Center
            ) { Text(label, color = fg, fontWeight = FontWeight.SemiBold, fontSize = 13.sp) }
        }
    }
}

@Composable
fun StatusChip(color: Color, text: String, modifier: Modifier = Modifier) {
    val p = pal()
    Row(
        modifier.clip(RoundedCornerShape(10.dp)).background(p.surface2)
            .border(1.dp, p.outline, RoundedCornerShape(10.dp))
            .padding(horizontal = 10.dp, vertical = 6.dp),
        verticalAlignment = Alignment.CenterVertically
    ) {
        Box(Modifier.size(8.dp).clip(CircleShape).background(color))
        Spacer(Modifier.width(7.dp))
        Text(text, style = MonoSmall, color = p.text)
    }
}

@Composable
fun SectionHeader(title: String, modifier: Modifier = Modifier) {
    val p = pal()
    Column(modifier) {
        Text(
            title.uppercase(), color = p.dim, fontSize = 12.sp,
            fontWeight = FontWeight.Bold, letterSpacing = 2.sp
        )
        Spacer(Modifier.height(6.dp))
        TickStrip(Modifier.width(64.dp), color = p.lime, height = 8)
    }
}

@Composable
fun EmptyState(icon: ImageVector, title: String, text: String, modifier: Modifier = Modifier) {
    val p = pal()
    Column(
        modifier.fillMaxWidth().padding(32.dp),
        horizontalAlignment = Alignment.CenterHorizontally
    ) {
        Box(
            Modifier.size(84.dp).clip(CircleShape).background(p.surface2)
                .border(1.dp, p.outline, CircleShape),
            contentAlignment = Alignment.Center
        ) { Icon(icon, null, tint = p.limeText, modifier = Modifier.size(38.dp)) }
        Spacer(Modifier.height(16.dp))
        Text(title, color = p.text, fontWeight = FontWeight.Bold, fontSize = 17.sp)
        Spacer(Modifier.height(6.dp))
        Text(text, color = p.dim, fontSize = 13.sp, lineHeight = 19.sp,
            textAlign = androidx.compose.ui.text.style.TextAlign.Center)
    }
}

@Composable
fun ConfirmDialog(
    title: String, text: String, confirmLabel: String,
    onConfirm: () -> Unit, onDismiss: () -> Unit
) {
    val p = pal()
    AlertDialog(
        onDismissRequest = onDismiss,
        containerColor = p.surface,
        title = { Text(title, color = p.text, fontWeight = FontWeight.Bold) },
        text = { Text(text, color = p.dim) },
        confirmButton = {
            TextButton(onClick = onConfirm) { Text(confirmLabel, color = p.danger, fontWeight = FontWeight.Bold) }
        },
        dismissButton = { TextButton(onClick = onDismiss) { Text("Отмена", color = p.dim) } }
    )
}

@Composable
fun InfoNote(text: String, modifier: Modifier = Modifier) {
    val p = pal()
    Text(
        text, modifier = modifier.fillMaxWidth(),
        color = p.dim, fontSize = 12.sp, lineHeight = 17.sp
    )
}
'''

FILES[K + "ui/ViewModelExt.kt"] = r'''package com.virtualruler.app.ui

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
'''

FILES[K + "ui/AppNav.kt"] = r'''package com.virtualruler.app.ui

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
'''

FILES[K + "ui/screens/HomeScreen.kt"] = r'''package com.virtualruler.app.ui.screens

import android.app.Application
import androidx.compose.animation.core.*
import androidx.compose.foundation.Canvas
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.rounded.*
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.geometry.CornerRadius
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.TextStyle
import androidx.compose.ui.text.drawText
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.rememberTextMeasurer
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.lifecycle.ViewModel
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import androidx.lifecycle.viewModelScope
import androidx.lifecycle.viewmodel.compose.viewModel
import com.google.ar.core.ArCoreApk
import com.virtualruler.app.data.MeasurementRepository
import com.virtualruler.app.data.SettingsRepository
import com.virtualruler.app.domain.*
import com.virtualruler.app.ui.*
import com.virtualruler.app.ui.theme.MonoSmall
import com.virtualruler.app.ui.theme.pal
import kotlinx.coroutines.delay
import kotlinx.coroutines.flow.*
import kotlinx.coroutines.launch

enum class ArStatus { CHECKING, READY, INSTALL, UNSUPPORTED, UNKNOWN }

class HomeViewModel(
    app: Application,
    repo: MeasurementRepository,
    settingsRepo: SettingsRepository
) : ViewModel() {
    data class Ui(val count: Int = 0, val last: Measurement? = null, val ar: ArStatus = ArStatus.CHECKING)

    private val arStatus = MutableStateFlow(ArStatus.CHECKING)

    val settings = settingsRepo.flow.stateIn(viewModelScope, SharingStarted.WhileSubscribed(5000), AppSettings())

    val ui: StateFlow<Ui> = combine(repo.items, arStatus) { items, ar ->
        Ui(items.size, items.firstOrNull(), ar)
    }.stateIn(viewModelScope, SharingStarted.WhileSubscribed(5000), Ui())

    init {
        viewModelScope.launch {
            repeat(12) {
                val a = ArCoreApk.getInstance().checkAvailability(app)
                val st = when (a) {
                    ArCoreApk.Availability.SUPPORTED_INSTALLED -> ArStatus.READY
                    ArCoreApk.Availability.SUPPORTED_NOT_INSTALLED,
                    ArCoreApk.Availability.SUPPORTED_APK_TOO_OLD -> ArStatus.INSTALL
                    ArCoreApk.Availability.UNSUPPORTED_DEVICE_NOT_CAPABLE -> ArStatus.UNSUPPORTED
                    ArCoreApk.Availability.UNKNOWN_CHECKING -> ArStatus.CHECKING
                    else -> ArStatus.UNKNOWN
                }
                arStatus.value = st
                if (st != ArStatus.CHECKING) return@launch
                delay(350)
            }
        }
    }
}

@Composable
fun HomeScreen(onAr: () -> Unit, onPhoto: () -> Unit, onHistory: () -> Unit, onSettings: () -> Unit) {
    val vm: HomeViewModel = viewModel(factory = appViewModel {
        HomeViewModel(it.app, it.measurements, it.settings)
    })
    val ui by vm.ui.collectAsStateWithLifecycle()
    val settings by vm.settings.collectAsStateWithLifecycle()
    val p = pal()

    Box(Modifier.fillMaxSize()) {
        GlowBackground(Modifier.fillMaxSize())
        Column(
            Modifier.fillMaxSize().verticalScroll(rememberScrollState())
                .statusBarsPadding().navigationBarsPadding()
                .padding(horizontal = 20.dp),
            verticalArrangement = Arrangement.spacedBy(16.dp)
        ) {
            Spacer(Modifier.height(8.dp))
            Row(
                Modifier.fillMaxWidth().stagedEntrance(0),
                verticalAlignment = Alignment.CenterVertically
            ) {
                Column(Modifier.weight(1f)) {
                    Text(
                        "ВИРТУАЛЬНАЯ", color = p.dim, fontSize = 13.sp,
                        fontWeight = FontWeight.Bold, letterSpacing = 4.sp
                    )
                    Text(
                        "ЛИНЕЙКА", color = p.text, fontSize = 34.sp,
                        fontWeight = FontWeight.Black, letterSpacing = 2.sp
                    )
                }
                IconButton(onClick = onSettings) {
                    Icon(Icons.Rounded.Settings, "Настройки", tint = p.dim)
                }
            }
            HeroRuler(Modifier.fillMaxWidth().height(150.dp).stagedEntrance(1), settings)

            val (arColor, arText) = when (ui.ar) {
                ArStatus.READY -> p.success to "ARCore готов"
                ArStatus.INSTALL -> p.warning to "ARCore нужно установить"
                ArStatus.UNSUPPORTED -> p.danger to "AR не поддерживается — доступен фото-режим"
                ArStatus.CHECKING -> p.cyan to "Проверка ARCore…"
                ArStatus.UNKNOWN -> p.dim to "ARCore: статус неизвестен"
            }
            Row(
                Modifier.fillMaxWidth().stagedEntrance(2),
                horizontalArrangement = Arrangement.spacedBy(10.dp)
            ) {
                StatusChip(arColor, arText)
                StatusChip(
                    p.limeText,
                    if (ui.count == 0) "замеров: 0"
                    else "замеров: ${ui.count} • ${ui.last?.let { MeasureMath.formatWithUnit(it.meters, settings) } ?: ""}"
                )
            }

            ModeCard(
                title = "Измерить в AR",
                desc = "Наведите камеру, поставьте две точки — расстояние посчитается в пространстве.",
                icon = Icons.Rounded.ViewInAr,
                gradient = listOf(Color(0xFF2E7D32), Color(0xFF7CB342), Color(0xFF29D3E8)),
                onClick = onAr,
                modifier = Modifier.fillMaxWidth().stagedEntrance(3)
            )
            ModeCard(
                title = "Измерить по фото",
                desc = "Задайте эталон известного размера, разметьте объект кистью и получите длину.",
                icon = Icons.Rounded.PhotoCamera,
                gradient = listOf(Color(0xFFB26A00), Color(0xFFFFB300), Color(0xFFFF3D81)),
                onClick = onPhoto,
                modifier = Modifier.fillMaxWidth().stagedEntrance(4)
            )

            Row(
                Modifier.fillMaxWidth().stagedEntrance(5),
                horizontalArrangement = Arrangement.spacedBy(12.dp)
            ) {
                OutlinedButton(
                    onClick = onHistory, modifier = Modifier.weight(1f),
                    shape = RoundedCornerShape(16.dp)
                ) {
                    Icon(Icons.Rounded.History, null, tint = p.limeText)
                    Spacer(Modifier.width(8.dp))
                    Text("История", color = p.text)
                    if (ui.count > 0) {
                        Spacer(Modifier.width(8.dp))
                        Badge(containerColor = p.lime, contentColor = p.onLime) { Text("${ui.count}") }
                    }
                }
                OutlinedButton(
                    onClick = onSettings, modifier = Modifier.weight(1f),
                    shape = RoundedCornerShape(16.dp)
                ) {
                    Icon(Icons.Rounded.Tune, null, tint = p.limeText)
                    Spacer(Modifier.width(8.dp))
                    Text("Настройки", color = p.text)
                }
            }

            InfoNote(
                "Приложение предназначено для предварительных бытовых измерений и не заменяет " +
                    "поверенные измерительные инструменты. Точность зависит от освещения, текстуры " +
                    "поверхности и стабильности трекинга.",
                modifier = Modifier.stagedEntrance(6)
            )
            Text("v1.0.0 • ARCore • Kotlin/Compose", style = MonoSmall, color = p.dim,
                modifier = Modifier.stagedEntrance(7))
            Spacer(Modifier.height(12.dp))
        }
    }
}

/** Живая линейка: сканирующий лазер и тикающее значение — визитная карточка приложения. */
@Composable
private fun HeroRuler(modifier: Modifier, settings: AppSettings) {
    val p = pal()
    val tm = rememberTextMeasurer()
    val tr = rememberInfiniteTransition(label = "hero")
    val t by tr.animateFloat(
        0f, 1f, infiniteRepeatable(tween(2600, easing = LinearEasing), RepeatMode.Restart), label = "scan"
    )
    val pulse by tr.animateFloat(
        0.6f, 1f, infiniteRepeatable(tween(900), RepeatMode.Reverse), label = "pulse"
    )
    Canvas(modifier.clip(RoundedCornerShape(22.dp))) {
        drawRoundRect(
            brush = Brush.linearGradient(listOf(p.surface, p.surface2)),
            cornerRadius = CornerRadius(22.dp.toPx())
        )
        val cy = size.height * 0.62f
        val left = 24.dp.toPx(); val right = size.width - 24.dp.toPx()
        val step = (right - left) / 40
        for (i in 0..40) {
            val x = left + step * i
            val tall = i % 5 == 0
            drawLine(
                color = if (tall) p.text.copy(alpha = 0.75f) else p.dim.copy(alpha = 0.4f),
                start = Offset(x, cy), end = Offset(x, cy - (if (tall) 22.dp.toPx() else 11.dp.toPx())),
                strokeWidth = if (tall) 2.4f else 1.2f
            )
        }
        drawLine(p.outline, Offset(left, cy), Offset(right, cy), 2f)
        val ax = left + (right - left) * 0.12f
        val bx = left + (right - left) * (0.12f + 0.76f * t)
        drawLine(p.lime.copy(alpha = 0.25f * pulse), Offset(ax, cy + 14.dp.toPx()), Offset(bx, cy + 14.dp.toPx()), 14f)
        drawLine(p.lime, Offset(ax, cy + 14.dp.toPx()), Offset(bx, cy + 14.dp.toPx()), 3.5f)
        for (x in listOf(ax, bx)) {
            drawCircle(p.lime.copy(alpha = 0.3f * pulse), 12.dp.toPx(), Offset(x, cy + 14.dp.toPx()))
            drawCircle(p.lime, 5.dp.toPx(), Offset(x, cy + 14.dp.toPx()))
        }
        val meters = 0.12 + 0.76 * t
        val label = MeasureMath.formatWithUnit(meters, settings)
        val tl = tm.measure(
            label,
            style = TextStyle(
                fontFamily = FontFamily.Monospace,
                fontWeight = FontWeight.Bold, fontSize = 26.sp, color = p.limeText
            )
        )
        drawText(tl, topLeft = Offset(size.width - tl.size.width - 20.dp.toPx(), 16.dp.toPx()))
        val cap = tm.measure(
            "ПРЕДВАРИТЕЛЬНОЕ ИЗМЕРЕНИЕ",
            style = TextStyle(fontSize = 9.sp, letterSpacing = 2.sp, color = p.dim, fontWeight = FontWeight.Bold)
        )
        drawText(cap, topLeft = Offset(20.dp.toPx(), 20.dp.toPx()))
    }
}
'''

FILES[K + "ui/screens/ar/ArRenderer.kt"] = r'''package com.virtualruler.app.ui.screens.ar

import android.app.Activity
import android.graphics.PointF
import android.opengl.GLES20
import android.opengl.GLSurfaceView
import android.opengl.Matrix
import android.os.Handler
import android.os.Looper
import com.google.ar.core.*
import java.nio.ByteBuffer
import java.nio.ByteOrder
import java.nio.FloatBuffer
import java.nio.ShortBuffer
import javax.microedition.khronos.egl.EGLConfig
import javax.microedition.khronos.opengles.GL10
import kotlin.math.PI
import kotlin.math.abs
import kotlin.math.acos
import kotlin.math.cos
import kotlin.math.sin
import kotlin.math.sqrt

data class ArFrameInfo(
    val tracking: Boolean = false,
    val hint: String? = null,
    val hitReady: Boolean = false,
    val pointCount: Int = 0,
    val distanceM: Float? = null,
    val preview: Boolean = false,
    val labelX: Float = 0f, val labelY: Float = 0f, val labelVisible: Boolean = false,
    val planeCount: Int = 0,
    val torchOn: Boolean = false,
    val ax: FloatArray? = null, val bx: FloatArray? = null
)

/**
 * ARCore-рендерер: фон камеры (external OES), плоскости, точки-якоря,
 * цилиндр-линия между точками, кольцо-курсор. Расстояние — евклидово, в метрах.
 */
class ArCoreRenderer(
    private val activity: Activity,
    private val onFrame: (ArFrameInfo) -> Unit,
    private val onError: (String) -> Unit
) : GLSurfaceView.Renderer {

    private val main = Handler(Looper.getMainLooper())
    private var session: Session? = null
    private var bg: Background? = null
    private var program = 0
    private var posH = 0; private var normH = 0
    private var mvpH = 0; private var modelH = 0; private var colorH = 0
    private var sphere: GlMesh? = null
    private var cylinder: GlMesh? = null
    private var ring: GlMesh? = null

    private var vpW = 1; private var vpH = 1
    private val anchors = ArrayList<Anchor>()
    private val planes = HashMap<Plane, PlaneGeom>()

    @Volatile private var pendingTap: PointF? = null
    @Volatile private var centerTap = false
    @Volatile private var clearReq = false
    @Volatile var showPlanes = true
    @Volatile private var torchDesired = false
    private var torchApplied = false
    @Volatile private var paused = false
    @Volatile private var closed = false
    private var failed = false
    private var lastSent: ArFrameInfo? = null

    private val view = FloatArray(16); private val proj = FloatArray(16)
    private val vp = FloatArray(16); private val model = FloatArray(16)
    private val mvp = FloatArray(16); private val rot = FloatArray(16); private val tmp = FloatArray(16)
    private val v4in = FloatArray(4); private val v4out = FloatArray(4)

    // ---- управление с UI-потока ----
    fun tap(x: Float, y: Float) { pendingTap = PointF(x, y) }
    fun placeCenter() { centerTap = true }
    fun reset() { clearReq = true }
    fun setTorch(on: Boolean) { torchDesired = on }

    fun resumeSession() {
        paused = false
        if (closed || failed) return
        try { session?.resume() }
        catch (e: CameraNotAvailableException) { fail("Камера занята другим приложением. Закройте его и вернитесь.") }
        catch (e: Exception) { fail("Не удалось запустить AR-сессию: ${e.message}") }
    }

    fun pauseSession() { paused = true; runCatching { session?.pause() } }

    /** Вызывать на GL-потоке (queueEvent). */
    fun closeSession() {
        if (closed) return
        closed = true
        runCatching { anchors.forEach { it.detach() } }
        anchors.clear(); planes.clear()
        runCatching { session?.close() }
        session = null
    }

    private fun fail(msg: String) {
        failed = true
        main.post { onError(msg) }
    }

    override fun onSurfaceCreated(gl: GL10?, config: EGLConfig?) {
        try {
            GLES20.glClearColor(0f, 0f, 0f, 1f)
            GLES20.glDisable(GLES20.GL_CULL_FACE)
            if (program == 0) {
                program = buildProgram(OBJ_VS, OBJ_FS)
                posH = GLES20.glGetAttribLocation(program, "a_Position")
                normH = GLES20.glGetAttribLocation(program, "a_Normal")
                mvpH = GLES20.glGetUniformLocation(program, "u_MVP")
                modelH = GLES20.glGetUniformLocation(program, "u_Model")
                colorH = GLES20.glGetUniformLocation(program, "u_Color")
                sphere = buildSphere(20, 14)
                cylinder = buildCylinder(20)
                ring = buildRing(0.55f, 1f, 40)
                bg = Background().also { it.create() }
            }
            if (session == null) {
                val s = Session(activity)
                val cfg = Config(s).apply {
                    updateMode = Config.UpdateMode.LATEST_CAMERA_IMAGE
                    planeFindingMode = Config.PlaneFindingMode.HORIZONTAL_AND_VERTICAL
                    focusMode = Config.FocusMode.AUTO
                    if (s.isDepthModeSupported(Config.DepthMode.AUTOMATIC))
                        depthMode = Config.DepthMode.AUTOMATIC
                }
                s.configure(cfg)
                s.setCameraTextureName(bg!!.textureId)
                s.setDisplayGeometry(rotation(), vpW, vpH)
                session = s
            }
            if (!paused) resumeSession()
        } catch (e: Exception) {
            fail("ARCore недоступен: ${e.message ?: e.javaClass.simpleName}")
        }
    }

    override fun onSurfaceChanged(gl: GL10?, width: Int, height: Int) {
        vpW = width.coerceAtLeast(1); vpH = height.coerceAtLeast(1)
        GLES20.glViewport(0, 0, vpW, vpH)
        runCatching { session?.setDisplayGeometry(rotation(), vpW, vpH) }
    }

    @Suppress("DEPRECATION")
    private fun rotation(): Int = activity.windowManager.defaultDisplay.rotation

    override fun onDrawFrame(gl: GL10?) {
        GLES20.glClear(GLES20.GL_COLOR_BUFFER_BIT or GLES20.GL_DEPTH_BUFFER_BIT)
        val s = session ?: return
        if (closed || paused || failed) return
        val frame = try { s.update() } catch (e: Exception) { return }

        if (torchDesired != torchApplied) {
            try {
                val c = s.config
                c.flashMode = if (torchDesired) Config.FlashMode.TORCH else Config.FlashMode.OFF
                s.configure(c)
                torchApplied = torchDesired
            } catch (e: Exception) {
                torchDesired = torchApplied
                main.post { onError("Вспышка не поддерживается на этом устройстве") }
            }
        }
        if (clearReq) { clearAnchors(); clearReq = false }

        runCatching { s.setDisplayGeometry(rotation(), vpW, vpH) }
        bg?.draw(frame)

        val camera = frame.camera
        val tracking = camera.trackingState == TrackingState.TRACKING
        var hitPose: Pose? = null

        if (tracking) {
            updatePlanes(frame)
            val tap = pendingTap; pendingTap = null
            val tapPos = if (centerTap) PointF(vpW / 2f, vpH / 2f) else tap
            centerTap = false
            if (tapPos != null) {
                pickHit(frame, tapPos.x, tapPos.y)?.let { hit ->
                    if (anchors.size >= 2) clearAnchors()
                    runCatching { anchors.add(hit.createAnchor()) }
                }
            }
            hitPose = pickHit(frame, vpW / 2f, vpH / 2f)?.hitPose
        }

        camera.getViewMatrix(view, 0)
        camera.getProjectionMatrix(proj, 0, 0.05f, 100f)
        Matrix.multiplyMM(vp, 0, proj, 0, view, 0)

        GLES20.glEnable(GLES20.GL_DEPTH_TEST)
        GLES20.glDepthMask(true)
        GLES20.glDisable(GLES20.GL_BLEND)
        GLES20.glUseProgram(program)

        val poses = anchors.map { it.pose }
        poses.forEachIndexed { i, pose ->
            setModel(pose.tx(), pose.ty(), pose.tz(), 0.014f)
            drawMesh(sphere!!, if (i == 0) LIME else CYAN)
        }

        var distance: Float? = null
        var preview = false
        var mid: FloatArray? = null
        if (poses.size == 2) {
            val a = poses[0]; val b = poses[1]
            distance = dist(a.tx(), a.ty(), a.tz(), b.tx(), b.ty(), b.tz())
            drawCylinderBetween(a.tx(), a.ty(), a.tz(), b.tx(), b.ty(), b.tz(), LIME)
            mid = floatArrayOf((a.tx() + b.tx()) / 2, (a.ty() + b.ty()) / 2, (a.tz() + b.tz()) / 2)
        } else if (poses.size == 1 && hitPose != null) {
            val a = poses[0]; val h = hitPose
            distance = dist(a.tx(), a.ty(), a.tz(), h.tx(), h.ty(), h.tz())
            preview = true
            drawCylinderBetween(a.tx(), a.ty(), a.tz(), h.tx(), h.ty(), h.tz(), AMBER)
            mid = floatArrayOf((a.tx() + h.tx()) / 2, (a.ty() + h.ty()) / 2, (a.tz() + h.tz()) / 2)
        }

        GLES20.glEnable(GLES20.GL_BLEND)
        GLES20.glBlendFunc(GLES20.GL_SRC_ALPHA, GLES20.GL_ONE_MINUS_SRC_ALPHA)
        GLES20.glDepthMask(false)
        if (tracking && hitPose != null) {
            hitPose.toMatrix(model, 0)
            Matrix.scaleM(model, 0, 0.028f, 0.028f, 0.028f)
            drawMesh(ring!!, floatArrayOf(LIME[0], LIME[1], LIME[2], 0.9f))
        }
        if (showPlanes) for (g in planes.values) drawPlane(g)
        GLES20.glDepthMask(true)
        GLES20.glDisable(GLES20.GL_BLEND)

        var lx = 0f; var ly = 0f; var labelVisible = false
        if (mid != null) {
            v4in[0] = mid[0]; v4in[1] = mid[1]; v4in[2] = mid[2]; v4in[3] = 1f
            Matrix.multiplyMV(v4out, 0, vp, 0, v4in, 0)
            val w = v4out[3]
            if (w > 0.001f) {
                lx = (v4out[0] / w * 0.5f + 0.5f) * vpW
                ly = (1f - (v4out[1] / w * 0.5f + 0.5f)) * vpH
                labelVisible = lx in -100f..(vpW + 100f) && ly in -100f..(vpH + 100f)
            }
        }
        val hint = when {
            !tracking -> trackingHint(camera.trackingFailureReason)
            planes.isEmpty() && hitPose == null -> "Наведите камеру на поверхность и медленно перемещайте телефон"
            anchors.any { it.trackingState != TrackingState.TRACKING } -> "Точка потеряна — сбросьте измерение"
            else -> null
        }
        val info = ArFrameInfo(
            tracking = tracking, hint = hint, hitReady = hitPose != null,
            pointCount = anchors.size, distanceM = distance, preview = preview,
            labelX = lx, labelY = ly, labelVisible = labelVisible && distance != null,
            planeCount = planes.size, torchOn = torchApplied && torchDesired,
            ax = poses.getOrNull(0)?.let { floatArrayOf(it.tx(), it.ty(), it.tz()) },
            bx = poses.getOrNull(1)?.let { floatArrayOf(it.tx(), it.ty(), it.tz()) }
        )
        if (changed(info)) { lastSent = info; main.post { if (!closed) onFrame(info) } }
    }

    private fun changed(n: ArFrameInfo): Boolean {
        val o = lastSent ?: return true
        if (o.tracking != n.tracking || o.hint != n.hint || o.hitReady != n.hitReady ||
            o.pointCount != n.pointCount || o.preview != n.preview ||
            o.labelVisible != n.labelVisible || o.planeCount != n.planeCount || o.torchOn != n.torchOn
        ) return true
        val d1 = o.distanceM; val d2 = n.distanceM
        if ((d1 == null) != (d2 == null)) return true
        if (d1 != null && d2 != null && abs(d1 - d2) > 0.0005f) return true
        if (abs(o.labelX - n.labelX) > 2f || abs(o.labelY - n.labelY) > 2f) return true
        return false
    }

    private fun trackingHint(r: Camera.TrackingFailureReason?): String = when (r) {
        Camera.TrackingFailureReason.INSUFFICIENT_LIGHT -> "Недостаточно света — включите вспышку или освещение"
        Camera.TrackingFailureReason.EXCESSIVE_MOTION -> "Слишком быстрое движение — перемещайте телефон медленнее"
        Camera.TrackingFailureReason.INSUFFICIENT_FEATURES -> "Мало визуальных деталей — наведите на текстурированную поверхность"
        Camera.TrackingFailureReason.CAMERA_UNAVAILABLE -> "Камера недоступна"
        else -> "Инициализация трекинга… медленно перемещайте телефон"
    }

    private fun pickHit(frame: Frame, x: Float, y: Float): HitResult? =
        frame.hitTest(x, y).firstOrNull { h ->
            val t = h.trackable
            val ok = t.trackingState == TrackingState.TRACKING
            when (t) {
                is Plane -> ok && t.isPoseInPolygon(h.hitPose)
                is DepthPoint, is Point -> ok
                else -> false
            }
        }

    private fun clearAnchors() {
        anchors.forEach { runCatching { it.detach() } }
        anchors.clear()
    }

    private fun updatePlanes(frame: Frame) {
        for (p in frame.getUpdatedTrackables(Plane::class.java)) {
            if (p.trackingState == TrackingState.STOPPED || p.subsumedBy != null) {
                planes.remove(p); continue
            }
            val poly = p.polygon
            poly.position(0)
            val n = poly.remaining() / 2
            if (n < 3) { planes.remove(p); continue }
            val arr = FloatArray(n * 3)
            for (i in 0 until n) {
                arr[i * 3] = poly.get(); arr[i * 3 + 1] = 0f; arr[i * 3 + 2] = poly.get()
            }
            val buf = fbuf(arr)
            val m = FloatArray(16); p.centerPose.toMatrix(m, 0)
            planes[p] = PlaneGeom(buf, n, m)
        }
    }

    private fun dist(ax: Float, ay: Float, az: Float, bx: Float, by: Float, bz: Float): Float {
        val dx = bx - ax; val dy = by - ay; val dz = bz - az
        return sqrt(dx * dx + dy * dy + dz * dz)
    }

    private fun setModel(tx: Float, ty: Float, tz: Float, scale: Float) {
        Matrix.setIdentityM(model, 0)
        Matrix.translateM(model, 0, tx, ty, tz)
        Matrix.scaleM(model, 0, scale, scale, scale)
    }

    private fun drawCylinderBetween(
        ax: Float, ay: Float, az: Float, bx: Float, by: Float, bz: Float, color: FloatArray
    ) {
        val dx = bx - ax; val dy = by - ay; val dz = bz - az
        val len = sqrt(dx * dx + dy * dy + dz * dz)
        if (len < 1e-4f) return
        val ux = dx / len; val uy = dy / len; val uz = dz / len
        // cross((0,1,0), (ux,uy,uz)) = (uz, 0, -ux)
        val cx = uz; val cy = 0f; val cz = -ux
        val axisLen = sqrt(cx * cx + cy * cy + cz * cz)
        Matrix.setIdentityM(rot, 0)
        if (axisLen > 1e-5f) {
            val deg = Math.toDegrees(acos(uy.coerceIn(-1f, 1f)).toDouble()).toFloat()
            Matrix.setRotateM(rot, 0, deg, cx / axisLen, cy / axisLen, cz / axisLen)
        } else if (uy < 0f) {
            Matrix.setRotateM(rot, 0, 180f, 1f, 0f, 0f)
        }
        Matrix.setIdentityM(tmp, 0)
        Matrix.translateM(tmp, 0, (ax + bx) / 2, (ay + by) / 2, (az + bz) / 2)
        Matrix.multiplyMM(model, 0, tmp, 0, rot, 0)
        Matrix.scaleM(model, 0, 0.006f, len, 0.006f)
        drawMesh(cylinder!!, color)
    }

    private fun drawMesh(mesh: GlMesh, color: FloatArray) {
        Matrix.multiplyMM(mvp, 0, vp, 0, model, 0)
        GLES20.glUniformMatrix4fv(mvpH, 1, false, mvp, 0)
        GLES20.glUniformMatrix4fv(modelH, 1, false, model, 0)
        GLES20.glUniform4fv(colorH, 1, color, 0)
        mesh.bind(posH, normH)
        GLES20.glDrawElements(GLES20.GL_TRIANGLES, mesh.indexCount, GLES20.GL_UNSIGNED_SHORT, mesh.indices)
        mesh.unbind(posH, normH)
    }

    private fun drawPlane(g: PlaneGeom) {
        Matrix.multiplyMM(mvp, 0, vp, 0, g.model, 0)
        GLES20.glUniformMatrix4fv(mvpH, 1, false, mvp, 0)
        GLES20.glUniformMatrix4fv(modelH, 1, false, g.model, 0)
        GLES20.glEnableVertexAttribArray(posH)
        GLES20.glVertexAttribPointer(posH, 3, GLES20.GL_FLOAT, false, 0, g.verts)
        GLES20.glDisableVertexAttribArray(normH)
        GLES20.glVertexAttrib3f(normH, 0f, 1f, 0f)
        GLES20.glUniform4fv(colorH, 1, floatArrayOf(CYAN[0], CYAN[1], CYAN[2], 0.10f), 0)
        GLES20.glDrawArrays(GLES20.GL_TRIANGLE_FAN, 0, g.count)
        GLES20.glUniform4fv(colorH, 1, floatArrayOf(CYAN[0], CYAN[1], CYAN[2], 0.45f), 0)
        GLES20.glDrawArrays(GLES20.GL_LINE_LOOP, 0, g.count)
        GLES20.glDisableVertexAttribArray(posH)
    }

    private class PlaneGeom(val verts: FloatBuffer, val count: Int, val model: FloatArray)
}

// ---------- шейдеры, сетки, фон ----------

private val LIME = floatArrayOf(0.78f, 1f, 0.24f, 1f)
private val CYAN = floatArrayOf(0.16f, 0.83f, 0.91f, 1f)
private val AMBER = floatArrayOf(1f, 0.70f, 0f, 1f)

private const val OBJ_VS = """
attribute vec4 a_Position;
attribute vec3 a_Normal;
uniform mat4 u_MVP;
uniform mat4 u_Model;
varying vec3 v_N;
void main() {
    gl_Position = u_MVP * a_Position;
    v_N = mat3(u_Model) * a_Normal;
}"""

private const val OBJ_FS = """
precision mediump float;
uniform vec4 u_Color;
varying vec3 v_N;
void main() {
    vec3 n = normalize(v_N);
    float l = 0.55 + 0.45 * max(dot(n, normalize(vec3(0.3, 0.8, 0.5))), 0.0);
    gl_FragColor = vec4(u_Color.rgb * l, u_Color.a);
}"""

private const val BG_VS = """
attribute vec4 a_Position;
attribute vec2 a_TexCoord;
varying vec2 v_TexCoord;
void main() { gl_Position = a_Position; v_TexCoord = a_TexCoord; }"""

private const val BG_FS = """
#extension GL_OES_EGL_image_external : require
precision mediump float;
varying vec2 v_TexCoord;
uniform samplerExternalOES sTexture;
void main() { gl_FragColor = texture2D(sTexture, v_TexCoord); }"""

private val QUAD = floatArrayOf(-1f, -1f, 1f, -1f, -1f, 1f, 1f, 1f)

private fun shader(type: Int, src: String): Int {
    val s = GLES20.glCreateShader(type)
    GLES20.glShaderSource(s, src)
    GLES20.glCompileShader(s)
    val ok = IntArray(1)
    GLES20.glGetShaderiv(s, GLES20.GL_COMPILE_STATUS, ok, 0)
    if (ok[0] == 0) throw RuntimeException("Shader: " + GLES20.glGetShaderInfoLog(s))
    return s
}

private fun buildProgram(vs: String, fs: String): Int {
    val p = GLES20.glCreateProgram()
    GLES20.glAttachShader(p, shader(GLES20.GL_VERTEX_SHADER, vs))
    GLES20.glAttachShader(p, shader(GLES20.GL_FRAGMENT_SHADER, fs))
    GLES20.glLinkProgram(p)
    val ok = IntArray(1)
    GLES20.glGetProgramiv(p, GLES20.GL_LINK_STATUS, ok, 0)
    if (ok[0] == 0) throw RuntimeException("Link: " + GLES20.glGetProgramInfoLog(p))
    return p
}

private fun fbuf(a: FloatArray): FloatBuffer =
    ByteBuffer.allocateDirect(a.size * 4).order(ByteOrder.nativeOrder()).asFloatBuffer()
        .apply { put(a).position(0) }

private fun sbuf(a: ShortArray): ShortBuffer =
    ByteBuffer.allocateDirect(a.size * 2).order(ByteOrder.nativeOrder()).asShortBuffer()
        .apply { put(a).position(0) }

private class GlMesh(pos: FloatArray, norm: FloatArray, idx: ShortArray) {
    val positions: FloatBuffer = fbuf(pos)
    val normals: FloatBuffer = fbuf(norm)
    val indices: ShortBuffer = sbuf(idx)
    val indexCount = idx.size
    fun bind(posH: Int, normH: Int) {
        GLES20.glEnableVertexAttribArray(posH)
        GLES20.glVertexAttribPointer(posH, 3, GLES20.GL_FLOAT, false, 0, positions)
        GLES20.glEnableVertexAttribArray(normH)
        GLES20.glVertexAttribPointer(normH, 3, GLES20.GL_FLOAT, false, 0, normals)
    }
    fun unbind(posH: Int, normH: Int) {
        GLES20.glDisableVertexAttribArray(posH)
        GLES20.glDisableVertexAttribArray(normH)
    }
}

private fun buildSphere(seg: Int, rings: Int): GlMesh {
    val pos = ArrayList<Float>(); val norm = ArrayList<Float>(); val idx = ArrayList<Short>()
    for (r in 0..rings) {
        val phi = r.toFloat() / rings * PI.toFloat()
        for (s in 0..seg) {
            val th = s.toFloat() / seg * 2f * PI.toFloat()
            val x = sin(phi) * cos(th); val y = cos(phi); val z = sin(phi) * sin(th)
            pos.add(x); pos.add(y); pos.add(z); norm.add(x); norm.add(y); norm.add(z)
        }
    }
    for (r in 0 until rings) for (s in 0 until seg) {
        val a = (r * (seg + 1) + s).toShort(); val b = (a + seg + 1).toShort()
        idx.add(a); idx.add(b); idx.add((a + 1).toShort())
        idx.add((a + 1).toShort()); idx.add(b); idx.add((b + 1).toShort())
    }
    return GlMesh(pos.toFloatArray(), norm.toFloatArray(), idx.toShortArray())
}

private fun buildCylinder(seg: Int): GlMesh {
    val pos = ArrayList<Float>(); val norm = ArrayList<Float>(); val idx = ArrayList<Short>()
    for (row in 0..1) {
        val y = if (row == 0) 0.5f else -0.5f
        for (i in 0..seg) {
            val th = i.toFloat() / seg * 2f * PI.toFloat()
            val x = cos(th); val z = sin(th)
            pos.add(x); pos.add(y); pos.add(z); norm.add(x); norm.add(0f); norm.add(z)
        }
    }
    for (i in 0 until seg) {
        val a = i.toShort(); val b = (i + seg + 1).toShort()
        idx.add(a); idx.add(b); idx.add((a + 1).toShort())
        idx.add((a + 1).toShort()); idx.add(b); idx.add((b + 1).toShort())
    }
    return GlMesh(pos.toFloatArray(), norm.toFloatArray(), idx.toShortArray())
}

private fun buildRing(ri: Float, ro: Float, seg: Int): GlMesh {
    val pos = ArrayList<Float>(); val norm = ArrayList<Float>(); val idx = ArrayList<Short>()
    for (i in 0..seg) {
        val th = i.toFloat() / seg * 2f * PI.toFloat()
        val c = cos(th); val s = sin(th)
        pos.add(ri * c); pos.add(0f); pos.add(ri * s); norm.add(0f); norm.add(1f); norm.add(0f)
        pos.add(ro * c); pos.add(0f); pos.add(ro * s); norm.add(0f); norm.add(1f); norm.add(0f)
    }
    for (i in 0 until seg) {
        val a = (i * 2).toShort()
        idx.add(a); idx.add((a + 1).toShort()); idx.add((a + 2).toShort())
        idx.add((a + 1).toShort()); idx.add((a + 3).toShort()); idx.add((a + 2).toShort())
    }
    return GlMesh(pos.toFloatArray(), norm.toFloatArray(), idx.toShortArray())
}

private class Background {
    var textureId = -1
    private var program = 0; private var posH = 0; private var texH = 0
    private val quadPos = fbuf(QUAD)
    private val quadTex = fbuf(FloatArray(8))
    private val transformed = FloatArray(8)

    fun create() {
        val ids = IntArray(1)
        GLES20.glGenTextures(1, ids, 0)
        textureId = ids[0]
        GLES20.glBindTexture(0x8D65 /* GL_TEXTURE_EXTERNAL_OES */, textureId)
        GLES20.glTexParameteri(0x8D65, GLES20.GL_TEXTURE_MIN_FILTER, GLES20.GL_LINEAR)
        GLES20.glTexParameteri(0x8D65, GLES20.GL_TEXTURE_MAG_FILTER, GLES20.GL_LINEAR)
        GLES20.glTexParameteri(0x8D65, GLES20.GL_TEXTURE_WRAP_S, GLES20.GL_CLAMP_TO_EDGE)
        GLES20.glTexParameteri(0x8D65, GLES20.GL_TEXTURE_WRAP_T, GLES20.GL_CLAMP_TO_EDGE)
        program = buildProgram(BG_VS, BG_FS)
        posH = GLES20.glGetAttribLocation(program, "a_Position")
        texH = GLES20.glGetAttribLocation(program, "a_TexCoord")
    }

    fun draw(frame: Frame) {
        if (frame.timestamp == 0L) return
        frame.transformCoordinates2d(
            Coordinates2d.OPENGL_NORMALIZED_DEVICE_COORDINATES, QUAD,
            Coordinates2d.TEXTURE_NORMALIZED, transformed
        )
        quadTex.position(0); quadTex.put(transformed); quadTex.position(0)
        GLES20.glDisable(GLES20.GL_DEPTH_TEST)
        GLES20.glDepthMask(false)
        GLES20.glUseProgram(program)
        GLES20.glActiveTexture(GLES20.GL_TEXTURE0)
        GLES20.glBindTexture(0x8D65, textureId)
        GLES20.glEnableVertexAttribArray(posH)
        GLES20.glVertexAttribPointer(posH, 2, GLES20.GL_FLOAT, false, 0, quadPos)
        GLES20.glEnableVertexAttribArray(texH)
        GLES20.glVertexAttribPointer(texH, 2, GLES20.GL_FLOAT, false, 0, quadTex)
        GLES20.glDrawArrays(GLES20.GL_TRIANGLE_STRIP, 0, 4)
        GLES20.glDisableVertexAttribArray(posH)
        GLES20.glDisableVertexAttribArray(texH)
        GLES20.glDepthMask(true)
        GLES20.glEnable(GLES20.GL_DEPTH_TEST)
    }
}
'''

FILES[K + "ui/screens/ar/ArMeasureScreen.kt"] = r'''package com.virtualruler.app.ui.screens.ar

import android.Manifest
import android.app.Activity
import android.content.pm.PackageManager
import android.graphics.Bitmap
import android.opengl.GLSurfaceView
import android.os.Handler
import android.os.Looper
import android.view.PixelCopy
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.animation.animateColorAsState
import androidx.compose.animation.core.*
import androidx.compose.foundation.Canvas
import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.rounded.*
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.drawscope.Stroke
import androidx.compose.ui.graphics.vector.ImageVector
import androidx.compose.ui.hapticfeedback.HapticFeedbackType
import androidx.compose.ui.layout.layout
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.platform.LocalHapticFeedback
import androidx.compose.ui.platform.LocalLifecycleOwner
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.compose.ui.viewinterop.AndroidView
import androidx.core.content.ContextCompat
import androidx.lifecycle.Lifecycle
import androidx.lifecycle.LifecycleEventObserver
import androidx.lifecycle.ViewModel
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import androidx.lifecycle.viewModelScope
import androidx.lifecycle.viewmodel.compose.viewModel
import com.google.ar.core.ArCoreApk
import com.google.gson.JsonArray
import com.google.gson.JsonObject
import com.virtualruler.app.data.MeasurementRepository
import com.virtualruler.app.data.SettingsRepository
import com.virtualruler.app.domain.*
import com.virtualruler.app.ui.*
import com.virtualruler.app.ui.theme.ValueStyle
import com.virtualruler.app.ui.theme.pal
import com.virtualruler.app.util.ImageUtils
import com.virtualruler.app.util.SoundFeedback
import kotlinx.coroutines.delay
import kotlinx.coroutines.flow.*
import kotlinx.coroutines.launch
import kotlinx.coroutines.suspendCancellableCoroutine
import java.io.FileOutputStream
import kotlin.coroutines.resume
import kotlin.math.hypot
import kotlin.math.roundToInt

class ArViewModel(
    private val repo: MeasurementRepository,
    private val settingsRepo: SettingsRepository
) : ViewModel() {
    val settings = settingsRepo.flow.stateIn(viewModelScope, SharingStarted.Eagerly, AppSettings())
    private val _ui = MutableStateFlow(ArFrameInfo())
    val ui: StateFlow<ArFrameInfo> = _ui
    private val _grid = MutableStateFlow(true)
    val grid: StateFlow<Boolean> = _grid
    private val _error = MutableStateFlow<String?>(null)
    val error: StateFlow<String?> = _error
    private val _toast = MutableStateFlow<String?>(null)
    val toast: StateFlow<String?> = _toast
    var saving by mutableStateOf(false); private set

    init { viewModelScope.launch { _grid.value = settingsRepo.flow.first().showGrid } }

    fun onFrame(info: ArFrameInfo) { _ui.value = info }
    fun onError(msg: String) { if (msg.contains("Вспышка")) _toast.value = msg else _error.value = msg }
    fun consumeToast() { _toast.value = null }
    fun clearError() { _error.value = null }
    fun setGrid(v: Boolean) { _grid.value = v }
    fun cycleUnit() {
        val cur = settings.value.unit
        val next = UnitSystem.entries[(cur.ordinal + 1) % UnitSystem.entries.size]
        viewModelScope.launch { settingsRepo.setUnit(next) }
    }
    fun toggleSound() { viewModelScope.launch { settingsRepo.setSound(!settings.value.sound) } }

    fun pointsJson(): String? {
        val u = _ui.value
        val a = u.ax ?: return null; val b = u.bx ?: return null
        fun arr(p: FloatArray) = JsonArray().apply { p.forEach { add(it) } }
        return JsonObject().apply {
            add("a", arr(a)); add("b", arr(b)); addProperty("units", "m")
        }.toString()
    }

    suspend fun save(bitmap: Bitmap): String? {
        val u = _ui.value
        val d = u.distanceM ?: return null
        saving = true
        val s = settings.value
        val label = MeasureMath.formatWithUnit(d.toDouble(), s)
        val annotated = ImageUtils.annotateAr(bitmap, label)
        val m = repo.save(MeasureMode.AR, d.toDouble(), annotated, "AR • 2 точки", pointsJson())
        saving = false
        if (m != null) SoundFeedback.confirm()
        return m?.let { label }
    }
}

private suspend fun captureSurface(view: GLSurfaceView): Bitmap? =
    suspendCancellableCoroutine { cont ->
        try {
            val bmp = Bitmap.createBitmap(
                view.width.coerceAtLeast(1), view.height.coerceAtLeast(1), Bitmap.Config.ARGB_8888
            )
            PixelCopy.request(view, bmp, { result ->
                cont.resume(if (result == PixelCopy.SUCCESS) bmp else null)
            }, Handler(Looper.getMainLooper()))
        } catch (e: Exception) { cont.resume(null) }
    }

private enum class Stage { CHECKING, PERMISSION, INSTALL, UNSUPPORTED, READY }

@Composable
fun ArMeasureScreen(onBack: () -> Unit, onOpenPhoto: () -> Unit) {
    val context = LocalContext.current
    val activity = context as Activity
    val vm: ArViewModel = viewModel(factory = appViewModel { ArViewModel(it.measurements, it.settings) })
    val ui by vm.ui.collectAsStateWithLifecycle()
    val settings by vm.settings.collectAsStateWithLifecycle()
    val grid by vm.grid.collectAsStateWithLifecycle()
    val error by vm.error.collectAsStateWithLifecycle()
    val toast by vm.toast.collectAsStateWithLifecycle()
    val p = pal()
    val scope = rememberCoroutineScope()
    val snackbar = remember { SnackbarHostState() }
    val haptic = LocalHapticFeedback.current

    var stage by remember { mutableStateOf(Stage.CHECKING) }
    var installRequested by remember { mutableStateOf(false) }
    var viewKey by remember { mutableIntStateOf(0) }
    var renderer by remember { mutableStateOf<ArCoreRenderer?>(null) }
    var glView by remember { mutableStateOf<GLSurfaceView?>(null) }

    val permLauncher = rememberLauncherForActivityResult(ActivityResultContracts.RequestPermission()) { granted ->
        stage = if (granted) Stage.READY else Stage.PERMISSION
    }

    LaunchedEffect(stage) {
        if (stage != Stage.CHECKING) return@LaunchedEffect
        var result: ArCoreApk.Availability? = null
        repeat(14) {
            val a = ArCoreApk.getInstance().checkAvailability(context)
            if (a != ArCoreApk.Availability.UNKNOWN_CHECKING) { result = a; return@repeat }
            delay(300)
        }
        stage = when (result) {
            ArCoreApk.Availability.SUPPORTED_INSTALLED ->
                if (ContextCompat.checkSelfPermission(context, Manifest.permission.CAMERA) == PackageManager.PERMISSION_GRANTED)
                    Stage.READY else Stage.PERMISSION
            ArCoreApk.Availability.SUPPORTED_NOT_INSTALLED,
            ArCoreApk.Availability.SUPPORTED_APK_TOO_OLD -> Stage.INSTALL
            else -> Stage.UNSUPPORTED
        }
    }

    val lifecycleOwner = LocalLifecycleOwner.current
    DisposableEffect(lifecycleOwner) {
        val obs = LifecycleEventObserver { _, e ->
            if (e == Lifecycle.Event.ON_RESUME && installRequested) {
                installRequested = false
                stage = Stage.CHECKING
            }
        }
        lifecycleOwner.lifecycle.addObserver(obs)
        onDispose { lifecycleOwner.lifecycle.removeObserver(obs) }
    }

    LaunchedEffect(toast) { toast?.let { snackbar.showSnackbar(it); vm.consumeToast() } }

    var prevCount by remember { mutableIntStateOf(0) }
    LaunchedEffect(ui.pointCount) {
        if (ui.pointCount > prevCount) {
            SoundFeedback.tick()
            haptic.performHapticFeedback(HapticFeedbackType.LongPress)
        }
        prevCount = ui.pointCount
    }

    Box(Modifier.fillMaxSize().background(Color.Black)) {
        when {
            error != null -> StatusCard(
                Icons.Rounded.ErrorOutline, "AR-сессия остановлена", error!!,
                primary = "Перезапустить" to { vm.clearError(); viewKey++; stage = Stage.CHECKING },
                secondary = "К фото-режиму" to onOpenPhoto, onBack = onBack
            )
            stage == Stage.CHECKING -> StatusCard(
                Icons.Rounded.HourglassEmpty, "Проверка ARCore…",
                "Определяем поддержку дополненной реальности на этом устройстве.",
                primary = null, secondary = null, onBack = onBack, progress = true
            )
            stage == Stage.PERMISSION -> StatusCard(
                Icons.Rounded.PhotoCamera, "Нужен доступ к камере",
                "Камера используется для трекинга пространства и измерения расстояний. Кадры не покидают устройство.",
                primary = "Разрешить камеру" to { permLauncher.launch(Manifest.permission.CAMERA) },
                secondary = "К фото-режиму" to onOpenPhoto, onBack = onBack
            )
            stage == Stage.INSTALL -> StatusCard(
                Icons.Rounded.SystemUpdate, "Установите ARCore",
                "Для AR-измерений нужен сервис «Google Play Services for AR». Нажмите кнопку — откроется Play Market.",
                primary = "Установить ARCore" to {
                    try {
                        when (ArCoreApk.getInstance().requestInstall(activity, true)) {
                            ArCoreApk.InstallStatus.INSTALLED -> stage = Stage.CHECKING
                            ArCoreApk.InstallStatus.INSTALL_REQUESTED -> installRequested = true
                            null -> {}
                        }
                    } catch (e: Exception) { stage = Stage.UNSUPPORTED }
                },
                secondary = "К фото-режиму" to onOpenPhoto, onBack = onBack
            )
            stage == Stage.UNSUPPORTED -> StatusCard(
                Icons.Rounded.DevicesOther, "AR недоступен на этом устройстве",
                "Устройство (или эмулятор) не поддерживает ARCore. Доступен полнофункциональный фото-режим: измерение по эталону на снимке.",
                primary = "Измерить по фото" to onOpenPhoto, secondary = null, onBack = onBack
            )
            else -> {
                val view = remember(viewKey) {
                    GLSurfaceView(context).apply {
                        setEGLContextClientVersion(2)
                        setEGLConfigChooser(8, 8, 8, 8, 16, 0)
                        preserveEGLContextOnPause = true
                        val r = ArCoreRenderer(activity, vm::onFrame, vm::onError)
                        r.showPlanes = grid
                        renderer = r
                        setRenderer(r)
                        renderMode = GLSurfaceView.RENDERMODE_CONTINUOUSLY
                        var downX = 0f; var downY = 0f
                        setOnTouchListener { v, e ->
                            when (e.actionMasked) {
                                android.view.MotionEvent.ACTION_DOWN -> { downX = e.x; downY = e.y }
                                android.view.MotionEvent.ACTION_UP -> {
                                    if (hypot(e.x - downX, e.y - downY) < 24f) r.tap(e.x, e.y)
                                    v.performClick()
                                }
                            }
                            true
                        }
                    }.also { glView = it }
                }
                DisposableEffect(lifecycleOwner, view) {
                    val obs = LifecycleEventObserver { _, e ->
                        when (e) {
                            Lifecycle.Event.ON_RESUME -> { view.onResume(); renderer?.resumeSession() }
                            Lifecycle.Event.ON_PAUSE -> { renderer?.pauseSession(); view.onPause() }
                            else -> {}
                        }
                    }
                    lifecycleOwner.lifecycle.addObserver(obs)
                    onDispose {
                        lifecycleOwner.lifecycle.removeObserver(obs)
                        view.queueEvent { renderer?.closeSession() }
                    }
                }
                LaunchedEffect(grid) { renderer?.showPlanes = grid }

                AndroidView(factory = { view }, modifier = Modifier.fillMaxSize())

                ArOverlay(
                    ui = ui, settings = settings, grid = grid,
                    onBack = onBack,
                    onToggleSound = vm::toggleSound,
                    onToggleTorch = { renderer?.setTorch(!ui.torchOn) },
                    onToggleGrid = { vm.setGrid(!grid) },
                    onCycleUnit = vm::cycleUnit,
                    onPlace = { renderer?.placeCenter() },
                    onReset = { renderer?.reset() },
                    onSave = {
                        scope.launch {
                            val v = glView ?: return@launch
                            val bmp = captureSurface(v)
                            if (bmp == null) { snackbar.showSnackbar("Не удалось снять кадр"); return@launch }
                            val label = vm.save(bmp)
                            snackbar.showSnackbar(if (label != null) "Сохранено: $label" else "Нет измерения для сохранения")
                        }
                    },
                    onShare = {
                        scope.launch {
                            val v = glView ?: return@launch
                            val d = ui.distanceM ?: return@launch
                            val bmp = captureSurface(v)
                            if (bmp == null) { snackbar.showSnackbar("Не удалось снять кадр"); return@launch }
                            val label = MeasureMath.formatWithUnit(d.toDouble(), settings)
                            val annotated = ImageUtils.annotateAr(bmp, label)
                            val f = ImageUtils.cacheFile(context, "share_ar.jpg")
                            FileOutputStream(f).use { annotated.compress(Bitmap.CompressFormat.JPEG, 92, it) }
                            runCatching {
                                context.startActivity(ImageUtils.shareIntent(context, f, "Виртуальная линейка: $label (AR)"))
                            }
                        }
                    },
                    saving = vm.saving
                )
            }
        }
        SnackbarHost(snackbar, Modifier.align(Alignment.BottomCenter).navigationBarsPadding())
    }
}

@Composable
private fun StatusCard(
    icon: ImageVector,
    title: String, text: String,
    primary: Pair<String, () -> Unit>?, secondary: Pair<String, () -> Unit>?,
    onBack: () -> Unit, progress: Boolean = false
) {
    val p = pal()
    Box(Modifier.fillMaxSize().background(p.bg)) {
        GlowBackground(Modifier.fillMaxSize())
        Column(
            Modifier.fillMaxSize().statusBarsPadding().navigationBarsPadding().padding(24.dp),
            verticalArrangement = Arrangement.Center, horizontalAlignment = Alignment.CenterHorizontally
        ) {
            Box(
                Modifier.size(88.dp).clip(CircleShape).background(p.surface2),
                contentAlignment = Alignment.Center
            ) { Icon(icon, null, tint = p.limeText, modifier = Modifier.size(40.dp)) }
            Spacer(Modifier.height(20.dp))
            Text(title, color = p.text, fontWeight = FontWeight.Bold, fontSize = 20.sp, textAlign = TextAlign.Center)
            Spacer(Modifier.height(10.dp))
            Text(text, color = p.dim, fontSize = 14.sp, lineHeight = 21.sp, textAlign = TextAlign.Center)
            if (progress) {
                Spacer(Modifier.height(20.dp))
                CircularProgressIndicator(color = p.lime, modifier = Modifier.size(28.dp), strokeWidth = 3.dp)
            }
            Spacer(Modifier.height(26.dp))
            if (primary != null) {
                Button(
                    onClick = primary.second,
                    colors = ButtonDefaults.buttonColors(containerColor = p.lime, contentColor = p.onLime),
                    shape = RoundedCornerShape(16.dp)
                ) { Text(primary.first, fontWeight = FontWeight.Bold) }
                Spacer(Modifier.height(10.dp))
            }
            if (secondary != null) {
                TextButton(onClick = secondary.second) { Text(secondary.first, color = p.cyan) }
            }
            TextButton(onClick = onBack) { Text("Назад", color = p.dim) }
        }
    }
}

@Composable
private fun ArOverlay(
    ui: ArFrameInfo, settings: AppSettings, grid: Boolean,
    onBack: () -> Unit, onToggleSound: () -> Unit, onToggleTorch: () -> Unit,
    onToggleGrid: () -> Unit, onCycleUnit: () -> Unit,
    onPlace: () -> Unit, onReset: () -> Unit, onSave: () -> Unit, onShare: () -> Unit,
    saving: Boolean
) {
    val p = pal()
    Box(Modifier.fillMaxSize()) {
        Row(
            Modifier.fillMaxWidth().align(Alignment.TopCenter)
                .background(Brush.verticalGradient(listOf(p.scrimTop, Color.Transparent)))
                .statusBarsPadding().padding(horizontal = 8.dp, vertical = 6.dp),
            verticalAlignment = Alignment.CenterVertically
        ) {
            IconButton(onBack) { Icon(Icons.Rounded.ArrowBack, "Назад", tint = Color.White) }
            val dot by animateColorAsState(if (ui.tracking) p.success else p.warning, label = "trk")
            Box(Modifier.size(9.dp).clip(CircleShape).background(dot))
            Spacer(Modifier.width(8.dp))
            Text("AR-линейка", color = Color.White, fontWeight = FontWeight.Bold, fontSize = 15.sp,
                modifier = Modifier.weight(1f))
            IconButton(onToggleSound) {
                Icon(if (settings.sound) Icons.Rounded.VolumeUp else Icons.Rounded.VolumeOff,
                    "Звук", tint = if (settings.sound) p.lime else Color.White.copy(alpha = 0.6f))
            }
            IconButton(onToggleTorch) {
                Icon(if (ui.torchOn) Icons.Rounded.FlashOn else Icons.Rounded.FlashOff,
                    "Вспышка", tint = if (ui.torchOn) p.amber else Color.White.copy(alpha = 0.6f))
            }
            IconButton(onToggleGrid) {
                Icon(if (grid) Icons.Rounded.GridOn else Icons.Rounded.GridOff,
                    "Плоскости", tint = if (grid) p.cyan else Color.White.copy(alpha = 0.6f))
            }
            Box(
                Modifier.clip(RoundedCornerShape(10.dp)).background(Color.White.copy(alpha = 0.14f))
                    .clickable(onClick = onCycleUnit).padding(horizontal = 12.dp, vertical = 8.dp)
            ) { Text(settings.unit.label, color = p.lime, fontWeight = FontWeight.Bold, fontSize = 13.sp) }
        }

        if (ui.hint != null) {
            Box(
                Modifier.align(Alignment.TopCenter).padding(top = 110.dp)
                    .clip(RoundedCornerShape(12.dp)).background(Color.Black.copy(alpha = 0.65f))
                    .padding(horizontal = 14.dp, vertical = 9.dp)
            ) { Text(ui.hint, color = Color.White, fontSize = 12.sp, textAlign = TextAlign.Center) }
        }

        Crosshair(Modifier.align(Alignment.Center), ready = ui.hitReady)

        if (ui.labelVisible && ui.distanceM != null) {
            val label = MeasureMath.formatWithUnit(ui.distanceM.toDouble(), settings)
            Box(
                Modifier.layout { m, c ->
                    val placeable = m.measure(c)
                    layout(placeable.width, placeable.height) {
                        placeable.placeRelative(
                            (ui.labelX - placeable.width / 2f).roundToInt(),
                            (ui.labelY - placeable.height * 1.6f).roundToInt()
                        )
                    }
                }
                    .clip(RoundedCornerShape(10.dp))
                    .background(if (ui.preview) p.amber else p.lime)
                    .padding(horizontal = 10.dp, vertical = 5.dp)
            ) {
                Text(
                    (if (ui.preview) "≈ " else "") + label,
                    color = p.onLime, fontWeight = FontWeight.Bold, fontSize = 13.sp, fontFamily = FontFamily.Monospace
                )
            }
        }

        Column(
            Modifier.fillMaxWidth().align(Alignment.BottomCenter)
                .background(Brush.verticalGradient(listOf(Color.Transparent, p.scrimBottom)))
                .navigationBarsPadding().padding(horizontal = 20.dp, vertical = 14.dp),
            horizontalAlignment = Alignment.CenterHorizontally
        ) {
            Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                PointChip("A", ui.pointCount >= 1, p.lime)
                PointChip("B", ui.pointCount >= 2, p.cyan)
                StatusChip(p.cyan, "плоскостей: ${ui.planeCount}")
            }
            Spacer(Modifier.height(8.dp))
            val value = ui.distanceM?.let { MeasureMath.format(it.toDouble(), settings.unit, settings.precision) } ?: "— —"
            Text(value + " " + settings.unit.label, style = ValueStyle, color = if (ui.preview) p.amber else p.lime)
            TickStrip(Modifier.width(180.dp), color = if (ui.preview) p.amber else p.lime, height = 10)
            Spacer(Modifier.height(12.dp))
            Button(
                onClick = { if (ui.pointCount >= 2) onReset() else onPlace() },
                enabled = ui.tracking && (ui.hitReady || ui.pointCount >= 2),
                colors = ButtonDefaults.buttonColors(containerColor = p.lime, contentColor = p.onLime),
                shape = RoundedCornerShape(18.dp),
                modifier = Modifier.fillMaxWidth().height(56.dp)
            ) {
                Icon(if (ui.pointCount >= 2) Icons.Rounded.RestartAlt else Icons.Rounded.Add, null)
                Spacer(Modifier.width(10.dp))
                Text(
                    when (ui.pointCount) {
                        0 -> "Поставить точку A"
                        1 -> "Поставить точку B"
                        else -> "Новое измерение"
                    },
                    fontWeight = FontWeight.Bold, fontSize = 16.sp
                )
            }
            Spacer(Modifier.height(10.dp))
            Row(horizontalArrangement = Arrangement.spacedBy(10.dp)) {
                OutlinedButton(
                    onClick = onReset, enabled = ui.pointCount > 0,
                    modifier = Modifier.weight(1f), shape = RoundedCornerShape(14.dp),
                    colors = ButtonDefaults.outlinedButtonColors(contentColor = Color.White)
                ) { Icon(Icons.Rounded.RestartAlt, null, Modifier.size(18.dp)); Spacer(Modifier.width(6.dp)); Text("Сброс") }
                OutlinedButton(
                    onClick = onSave, enabled = ui.pointCount == 2 && ui.distanceM != null && !saving,
                    modifier = Modifier.weight(1f), shape = RoundedCornerShape(14.dp),
                    colors = ButtonDefaults.outlinedButtonColors(contentColor = p.lime)
                ) { Icon(Icons.Rounded.Save, null, Modifier.size(18.dp)); Spacer(Modifier.width(6.dp)); Text("Сохранить") }
                OutlinedButton(
                    onClick = onShare, enabled = ui.pointCount == 2 && ui.distanceM != null,
                    modifier = Modifier.weight(1f), shape = RoundedCornerShape(14.dp),
                    colors = ButtonDefaults.outlinedButtonColors(contentColor = p.cyan)
                ) { Icon(Icons.Rounded.Share, null, Modifier.size(18.dp)); Spacer(Modifier.width(6.dp)); Text("Отправить") }
            }
        }
    }
}

@Composable
private fun PointChip(label: String, placed: Boolean, color: Color) {
    Row(
        Modifier.clip(RoundedCornerShape(10.dp))
            .background(if (placed) color.copy(alpha = 0.2f) else Color.White.copy(alpha = 0.08f))
            .padding(horizontal = 12.dp, vertical = 6.dp),
        verticalAlignment = Alignment.CenterVertically
    ) {
        Box(Modifier.size(8.dp).clip(CircleShape).background(if (placed) color else Color.Gray))
        Spacer(Modifier.width(6.dp))
        Text(label, color = if (placed) color else Color.Gray, fontWeight = FontWeight.Bold, fontSize = 13.sp)
    }
}

@Composable
private fun Crosshair(modifier: Modifier, ready: Boolean) {
    val p = pal()
    val tr = rememberInfiniteTransition(label = "ch")
    val pulse by tr.animateFloat(0.85f, 1.1f, infiniteRepeatable(tween(800), RepeatMode.Reverse), label = "p")
    val color by animateColorAsState(if (ready) p.lime else Color.White.copy(alpha = 0.45f), label = "c")
    Canvas(modifier.size(64.dp)) {
        val c = Offset(size.width / 2, size.height / 2)
        val r = size.minDimension / 2 * (if (ready) pulse else 0.9f) * 0.8f
        drawCircle(color, r, c, style = Stroke(2.5f))
        val t = 7.dp.toPx()
        for ((dx, dy) in listOf(1f to 0f, -1f to 0f, 0f to 1f, 0f to -1f)) {
            drawLine(
                color,
                Offset(c.x + dx * (r + 3f), c.y + dy * (r + 3f)),
                Offset(c.x + dx * (r + 3f + t), c.y + dy * (r + 3f + t)), 2.5f
            )
        }
        drawCircle(color, 3.dp.toPx(), c)
    }
}
'''

FILES[K + "ui/screens/photo/PhotoEditorState.kt"] = r'''package com.virtualruler.app.ui.screens.photo

import android.graphics.Bitmap
import android.graphics.Canvas
import android.graphics.PointF
import androidx.compose.runtime.*
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.ImageBitmap
import androidx.compose.ui.graphics.asImageBitmap
import androidx.compose.ui.graphics.toArgb
import androidx.compose.ui.unit.IntSize
import com.virtualruler.app.domain.MeasureMath
import com.virtualruler.app.util.ImageUtils

enum class PhotoTool(val label: String) { BRUSH("Кисть"), ERASER("Ластик"), REF("Эталон"), MEASURE("Объект") }

data class Stroke(val points: List<PointF>, val color: Int, val widthRel: Float, val erase: Boolean)

val BrushPalette = listOf(
    Color(0xFFC6FF3E), Color(0xFFFFB300), Color(0xFF29D3E8),
    Color(0xFFFF3D81), Color(0xFFFFFFFF), Color(0xFF3DDC84)
)

/** Состояние редактора фото. Всё хранится в пикселях исходного изображения. */
class PhotoEditorState(val bitmap: Bitmap) {
    val image: ImageBitmap = bitmap.asImageBitmap()
    val imgW = bitmap.width
    val imgH = bitmap.height
    private val minDim = minOf(imgW, imgH).toFloat()

    var viewSize by mutableStateOf(IntSize.Zero)
    var zoom by mutableStateOf(1f)
    var offset by mutableStateOf(Offset.Zero)

    var tool by mutableStateOf(PhotoTool.REF)
    var brushColor by mutableStateOf(BrushPalette[0])
    var brushWidth by mutableStateOf(0.012f)
    var paletteOpen by mutableStateOf(false)

    val strokes = mutableStateListOf<Stroke>()
    private val redoStack = ArrayList<Stroke>()
    var overlayRevision by mutableIntStateOf(0); private set
    var overlayImage by mutableStateOf<ImageBitmap?>(null); private set
    private var overlayBitmap: Bitmap? = null

    var liveStroke by mutableStateOf<List<PointF>?>(null)
    var liveRevision by mutableIntStateOf(0)

    var refPoints by mutableStateOf<List<PointF>>(emptyList())
    var objPoints by mutableStateOf<List<PointF>>(emptyList())
    var refMeters by mutableStateOf<Double?>(null)
    var showRefDialog by mutableStateOf(false)

    var maskBitmap by mutableStateOf<Bitmap?>(null)
    var maskImage by mutableStateOf<ImageBitmap?>(null)

    val fitScale: Float
        get() = if (viewSize.width == 0 || viewSize.height == 0) 1f
        else minOf(viewSize.width.toFloat() / imgW, viewSize.height.toFloat() / imgH)
    val scale: Float get() = fitScale * zoom

    fun screenToImage(p: Offset): Offset {
        val cx = viewSize.width / 2f; val cy = viewSize.height / 2f
        val x = (p.x - cx - offset.x) / scale + imgW / 2f
        val y = (p.y - cy - offset.y) / scale + imgH / 2f
        return Offset(x.coerceIn(0f, imgW.toFloat()), y.coerceIn(0f, imgH.toFloat()))
    }

    fun imageToScreen(p: PointF): Offset {
        val cx = viewSize.width / 2f; val cy = viewSize.height / 2f
        return Offset(
            cx + offset.x + (p.x - imgW / 2f) * scale,
            cy + offset.y + (p.y - imgH / 2f) * scale
        )
    }

    fun applyTransform(zoomChange: Float, pan: Offset, centroid: Offset) {
        val newZoom = (zoom * zoomChange).coerceIn(0.5f, 8f)
        val k = newZoom / zoom
        val c = Offset(viewSize.width / 2f, viewSize.height / 2f)
        offset = (centroid - c) * (1f - k) + offset * k + pan
        zoom = newZoom
    }

    fun pan(delta: Offset) { offset += delta }
    fun resetView() { zoom = 1f; offset = Offset.Zero }

    fun commitLive(points: List<PointF>, erase: Boolean) {
        if (points.isEmpty()) return
        strokes.add(Stroke(points.toList(), brushColor.toArgb(), brushWidth, erase))
        redoStack.clear()
        rerenderOverlay()
    }

    fun undo() {
        if (strokes.isEmpty()) return
        redoStack.add(strokes.removeAt(strokes.lastIndex))
        rerenderOverlay()
    }

    fun redo() {
        if (redoStack.isEmpty()) return
        strokes.add(redoStack.removeAt(redoStack.lastIndex))
        rerenderOverlay()
    }

    fun clearStrokes() {
        strokes.clear(); redoStack.clear()
        maskBitmap = null; maskImage = null
        rerenderOverlay()
    }

    fun setMask(mask: Bitmap) {
        val scaled = Bitmap.createScaledBitmap(mask, imgW, imgH, true)
        val px = IntArray(imgW * imgH)
        scaled.getPixels(px, 0, imgW, 0, 0, imgW, imgH)
        for (i in px.indices) {
            val c = px[i]
            val lum = ((c shr 16 and 0xFF) + (c shr 8 and 0xFF) + (c and 0xFF)) / 3
            px[i] = (lum.coerceIn(0, 200) shl 24) or 0x00C6FF3E
        }
        val out = Bitmap.createBitmap(imgW, imgH, Bitmap.Config.ARGB_8888)
        out.setPixels(px, 0, imgW, 0, 0, imgW, imgH)
        maskBitmap = out
        maskImage = out.asImageBitmap()
    }

    private fun rerenderOverlay() {
        val bmp = overlayBitmap
            ?: Bitmap.createBitmap(imgW, imgH, Bitmap.Config.ARGB_8888).also { overlayBitmap = it }
        bmp.eraseColor(0)
        val c = Canvas(bmp)
        for (s in strokes) ImageUtils.drawStroke(c, s, minDim)
        overlayImage = bmp.asImageBitmap()
        overlayRevision++
    }

    fun placeRef(p: PointF) {
        refPoints = if (refPoints.size >= 2) listOf(p) else refPoints + p
        if (refPoints.size == 2) showRefDialog = true
    }

    fun placeObj(p: PointF) {
        objPoints = if (objPoints.size >= 2) listOf(p) else objPoints + p
    }

    val refPx: Float?
        get() = refPoints.takeIf { it.size == 2 }
            ?.let { MeasureMath.distancePx(Offset(it[0].x, it[0].y), Offset(it[1].x, it[1].y)) }
    val objPx: Float?
        get() = objPoints.takeIf { it.size == 2 }
            ?.let { MeasureMath.distancePx(Offset(it[0].x, it[0].y), Offset(it[1].x, it[1].y)) }
    val resultMeters: Double?
        get() {
            val r = refPx; val o = objPx; val m = refMeters ?: return null
            if (r == null || o == null || r < 1f) return null
            return MeasureMath.photoMeters(m, r, o)
        }

    val hasMarkup: Boolean
        get() = strokes.isNotEmpty() || refPoints.isNotEmpty() || objPoints.isNotEmpty() || maskBitmap != null
}
'''

FILES[K + "ui/screens/photo/PhotoMeasureScreen.kt"] = r'''package com.virtualruler.app.ui.screens.photo

import android.app.Application
import android.graphics.Bitmap
import android.graphics.PointF
import android.net.Uri
import androidx.activity.compose.BackHandler
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.PickVisualMediaRequest
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.foundation.Canvas
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.gestures.*
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.foundation.verticalScroll
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.rounded.*
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.draw.clipToBounds
import androidx.compose.ui.geometry.CornerRadius
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.geometry.Size
import androidx.compose.ui.graphics.*
import androidx.compose.ui.graphics.drawscope.Stroke as DrawStroke
import androidx.compose.ui.graphics.vector.ImageVector
import androidx.compose.ui.hapticfeedback.HapticFeedbackType
import androidx.compose.ui.input.pointer.pointerInput
import androidx.compose.ui.layout.onSizeChanged
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.platform.LocalHapticFeedback
import androidx.compose.ui.text.TextStyle
import androidx.compose.ui.text.drawText
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.input.KeyboardType
import androidx.compose.ui.text.rememberTextMeasurer
import androidx.compose.ui.unit.*
import androidx.core.content.FileProvider
import androidx.lifecycle.ViewModel
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import androidx.lifecycle.viewModelScope
import androidx.lifecycle.viewmodel.compose.viewModel
import com.google.gson.JsonArray
import com.google.gson.JsonObject
import com.virtualruler.app.data.MeasurementRepository
import com.virtualruler.app.data.SegmentationRemote
import com.virtualruler.app.data.SettingsRepository
import com.virtualruler.app.domain.*
import com.virtualruler.app.ui.*
import com.virtualruler.app.ui.theme.MonoSmall
import com.virtualruler.app.ui.theme.ValueStyle
import com.virtualruler.app.ui.theme.pal
import com.virtualruler.app.util.ImageUtils
import com.virtualruler.app.util.SoundFeedback
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.flow.*
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext
import java.io.ByteArrayOutputStream
import java.io.File
import java.io.FileOutputStream
import kotlin.math.hypot
import kotlin.math.roundToInt

class PhotoViewModel(
    private val app: Application,
    private val repo: MeasurementRepository,
    private val settingsRepo: SettingsRepository
) : ViewModel() {
    val settings = settingsRepo.flow.stateIn(viewModelScope, SharingStarted.Eagerly, AppSettings())
    var editor by mutableStateOf<PhotoEditorState?>(null); private set
    var loading by mutableStateOf(false); private set
    var segmenting by mutableStateOf(false); private set
    var saving by mutableStateOf(false); private set
    private val _msg = MutableStateFlow<String?>(null)
    val msg: StateFlow<String?> = _msg
    fun consumeMsg() { _msg.value = null }

    fun load(uri: Uri) {
        loading = true
        viewModelScope.launch {
            val bmp = withContext(Dispatchers.IO) { ImageUtils.decode(app, uri) }
            loading = false
            if (bmp == null) { _msg.value = "Не удалось открыть изображение"; return@launch }
            editor = PhotoEditorState(bmp)
        }
    }

    fun close() { editor = null }

    private fun payloadJson(e: PhotoEditorState): String {
        fun pts(list: List<PointF>) = JsonArray().apply {
            list.forEach { p -> add(JsonArray().apply { add(p.x); add(p.y) }) }
        }
        return JsonObject().apply {
            addProperty("refPx", e.refPx ?: 0f)
            addProperty("objPx", e.objPx ?: 0f)
            addProperty("refMeters", e.refMeters ?: 0.0)
            add("ref", pts(e.refPoints)); add("obj", pts(e.objPoints))
        }.toString()
    }

    private fun composite(e: PhotoEditorState): Bitmap {
        val s = settings.value
        val refLabel = e.refMeters?.let { "Эталон: " + MeasureMath.formatWithUnit(it, s) }
        val objLabel = e.resultMeters?.let { "Объект: " + MeasureMath.formatWithUnit(it, s) }
        return ImageUtils.renderPhotoComposite(
            e.bitmap, e.maskBitmap, e.strokes.toList(), e.refPoints, e.objPoints, refLabel, objLabel
        )
    }

    fun save(onDone: (String) -> Unit) {
        val e = editor ?: return
        val meters = e.resultMeters ?: return
        saving = true
        viewModelScope.launch {
            val bmp = withContext(Dispatchers.Default) { composite(e) }
            val note = "Фото • эталон " + (e.refMeters?.let { MeasureMath.formatWithUnit(it, settings.value) } ?: "—")
            val m = repo.save(MeasureMode.PHOTO, meters, bmp, note, payloadJson(e))
            saving = false
            if (m != null) { SoundFeedback.confirm(); onDone(MeasureMath.formatWithUnit(meters, settings.value)) }
            else _msg.value = "Ошибка сохранения"
        }
    }

    fun share(onIntent: (File, String) -> Unit) {
        val e = editor ?: return
        val meters = e.resultMeters ?: return
        viewModelScope.launch {
            val bmp = withContext(Dispatchers.Default) { composite(e) }
            val f = withContext(Dispatchers.IO) {
                val file = ImageUtils.cacheFile(app, "share_photo.jpg")
                FileOutputStream(file).use { bmp.compress(Bitmap.CompressFormat.JPEG, 92, it) }
                file
            }
            onIntent(f, "Виртуальная линейка: " + MeasureMath.formatWithUnit(meters, settings.value) + " (по фото)")
        }
    }

    fun autoSegment() {
        val e = editor ?: return
        val url = settings.value.serverUrl
        if (url.isBlank() || segmenting) return
        segmenting = true
        viewModelScope.launch {
            val jpeg = withContext(Dispatchers.IO) {
                ByteArrayOutputStream().use { e.bitmap.compress(Bitmap.CompressFormat.JPEG, 85, it); it.toByteArray() }
            }
            val result = SegmentationRemote.segment(url, jpeg)
            segmenting = false
            result.onSuccess { e.setMask(it); SoundFeedback.tick(); _msg.value = "Маска получена — уточните кистью" }
                .onFailure { _msg.value = "Нейросервер: ${it.message ?: "ошибка соединения"}" }
        }
    }
}

@Composable
fun PhotoMeasureScreen(onBack: () -> Unit) {
    val context = LocalContext.current
    val vm: PhotoViewModel = viewModel(factory = appViewModel {
        PhotoViewModel(it.app, it.measurements, it.settings)
    })
    val settings by vm.settings.collectAsStateWithLifecycle()
    val msg by vm.msg.collectAsStateWithLifecycle()
    val p = pal()
    val snackbar = remember { SnackbarHostState() }
    val scope = rememberCoroutineScope()
    var captureUri by rememberSaveable { mutableStateOf<String?>(null) }
    var confirmExit by remember { mutableStateOf(false) }

    val pick = rememberLauncherForActivityResult(ActivityResultContracts.PickVisualMedia()) { uri ->
        if (uri != null) vm.load(uri)
    }
    val takePicture = rememberLauncherForActivityResult(ActivityResultContracts.TakePicture()) { ok ->
        val u = captureUri?.let(Uri::parse)
        if (ok && u != null) vm.load(u)
    }

    LaunchedEffect(msg) { msg?.let { snackbar.showSnackbar(it); vm.consumeMsg() } }

    val editor = vm.editor
    BackHandler(enabled = editor != null) {
        if (editor != null && editor.hasMarkup) confirmExit = true else vm.close()
    }
    if (confirmExit) {
        ConfirmDialog(
            "Закрыть без сохранения?", "Разметка и эталон будут потеряны.",
            "Закрыть", onConfirm = { confirmExit = false; vm.close() }, onDismiss = { confirmExit = false }
        )
    }

    Scaffold(containerColor = p.bg, snackbarHost = { SnackbarHost(snackbar) }) { padding ->
        Box(Modifier.fillMaxSize().padding(padding)) {
            if (editor == null) {
                PickerContent(
                    loading = vm.loading,
                    onGallery = { pick.launch(PickVisualMediaRequest(ActivityResultContracts.PickVisualMedia.ImageOnly)) },
                    onCamera = {
                        runCatching {
                            val f = ImageUtils.cacheFile(context, "capture.jpg")
                            val uri = FileProvider.getUriForFile(context, "${context.packageName}.fileprovider", f)
                            captureUri = uri.toString()
                            takePicture.launch(uri)
                        }.onFailure { scope.launch { snackbar.showSnackbar("Камера недоступна на устройстве") } }
                    },
                    onBack = onBack
                )
            } else {
                EditorContent(
                    editor = editor, settings = settings, vm = vm,
                    onBack = { if (editor.hasMarkup) confirmExit = true else vm.close() },
                    onSaved = { label -> scope.launch { snackbar.showSnackbar("Сохранено: $label") } },
                    onShare = { f, text ->
                        runCatching { context.startActivity(ImageUtils.shareIntent(context, f, text)) }
                    }
                )
            }
        }
    }
}

@Composable
private fun PickerContent(loading: Boolean, onGallery: () -> Unit, onCamera: () -> Unit, onBack: () -> Unit) {
    val p = pal()
    Box(Modifier.fillMaxSize()) {
        GlowBackground(Modifier.fillMaxSize())
        Column(
            Modifier.fillMaxSize().verticalScroll(rememberScrollState()).padding(20.dp),
            verticalArrangement = Arrangement.spacedBy(16.dp)
        ) {
            Row(verticalAlignment = Alignment.CenterVertically) {
                IconButton(onBack) { Icon(Icons.Rounded.ArrowBack, "Назад", tint = p.text) }
                Column {
                    Text("Измерение по фото", color = p.text, fontWeight = FontWeight.Bold, fontSize = 20.sp)
                    TickStrip(Modifier.width(90.dp), height = 8)
                }
            }
            ModeCard(
                "Из галереи", "Выберите готовый снимок объекта с эталоном в кадре.",
                Icons.Rounded.PhotoLibrary,
                listOf(Color(0xFF007C91), Color(0xFF29D3E8), Color(0xFFC6FF3E)),
                onGallery, Modifier.fillMaxWidth().stagedEntrance(0)
            )
            ModeCard(
                "Сделать снимок", "Сфотографируйте объект так, чтобы эталон лежал в той же плоскости.",
                Icons.Rounded.PhotoCamera,
                listOf(Color(0xFFB26A00), Color(0xFFFFB300), Color(0xFFFF3D81)),
                onCamera, Modifier.fillMaxWidth().stagedEntrance(1)
            )
            Column(
                Modifier.fillMaxWidth().stagedEntrance(2)
                    .clip(RoundedCornerShape(18.dp)).background(p.surface)
                    .border(1.dp, p.outline, RoundedCornerShape(18.dp)).padding(16.dp)
            ) {
                SectionHeader("Как это работает")
                Spacer(Modifier.height(10.dp))
                Text(
                    "1. Положите рядом с объектом предмет известного размера — банковскую карту (85,6 мм), " +
                        "монету 10 ₽ (22 мм) или лист A4 (297 мм).\n" +
                        "2. Отметьте эталон двумя точками и введите его длину.\n" +
                        "3. Отметьте объект двумя точками — длина посчитается по масштабу k = Lэт / pэт.\n\n" +
                        "Эталон и объект должны лежать примерно в одной плоскости, иначе перспектива внесёт ошибку.",
                    color = p.dim, fontSize = 13.sp, lineHeight = 20.sp
                )
            }
            if (loading) {
                Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.Center) {
                    CircularProgressIndicator(color = p.lime, modifier = Modifier.size(30.dp), strokeWidth = 3.dp)
                }
            }
        }
    }
}

@Composable
private fun EditorContent(
    editor: PhotoEditorState, settings: AppSettings, vm: PhotoViewModel,
    onBack: () -> Unit, onSaved: (String) -> Unit, onShare: (File, String) -> Unit
) {
    val p = pal()
    val haptic = LocalHapticFeedback.current
    val tm = rememberTextMeasurer()

    Column(Modifier.fillMaxSize()) {
        Row(
            Modifier.fillMaxWidth().background(p.surface).padding(horizontal = 6.dp, vertical = 4.dp),
            verticalAlignment = Alignment.CenterVertically
        ) {
            IconButton(onBack) { Icon(Icons.Rounded.Close, "Закрыть", tint = p.text) }
            Text("Разметка фото", color = p.text, fontWeight = FontWeight.Bold, modifier = Modifier.weight(1f))
            if (settings.serverUrl.isNotBlank()) {
                TextButton(onClick = vm::autoSegment, enabled = !vm.segmenting) {
                    if (vm.segmenting) CircularProgressIndicator(Modifier.size(16.dp), color = p.cyan, strokeWidth = 2.dp)
                    else Icon(Icons.Rounded.AutoAwesome, null, tint = p.cyan, modifier = Modifier.size(18.dp))
                    Spacer(Modifier.width(6.dp))
                    Text("Автоконтур β", color = p.cyan, fontSize = 12.sp)
                }
            }
            IconButton(editor::resetView) { Icon(Icons.Rounded.CenterFocusStrong, "Сброс вида", tint = p.dim) }
        }

        Box(
            Modifier.weight(1f).fillMaxWidth().clipToBounds().background(p.surface2)
                .onSizeChanged { editor.viewSize = it }
                .pointerInput(editor) {
                    awaitEachGesture {
                        val down = awaitFirstDown()
                        down.consume()
                        val tool = editor.tool
                        var lastPos = down.position
                        var totalMove = 0f
                        var multi = false
                        val live = if (tool == PhotoTool.BRUSH || tool == PhotoTool.ERASER)
                            ArrayList<PointF>().apply {
                                val ip = editor.screenToImage(down.position)
                                add(PointF(ip.x, ip.y))
                                editor.liveStroke = toList(); editor.liveRevision++
                            } else null
                        do {
                            val event = awaitPointerEvent()
                            val changes = event.changes
                            if (changes.count { it.pressed } >= 2) {
                                multi = true
                                editor.liveStroke = null; live?.clear()
                                val z = changes.calculateZoom()
                                val pan = changes.calculatePan()
                                val c = changes.calculateCentroid()
                                editor.applyTransform(z, pan, c)
                                changes.forEach { it.consume() }
                            } else {
                                val ch = changes.firstOrNull() ?: break
                                if (ch.pressed) {
                                    val delta = ch.position - ch.previousPosition
                                    totalMove += hypot(delta.x, delta.y)
                                    if (live != null && !multi) {
                                        val ip = editor.screenToImage(ch.position)
                                        live.add(PointF(ip.x, ip.y))
                                        editor.liveStroke = live.toList(); editor.liveRevision++
                                        ch.consume()
                                    } else if (!multi && totalMove > 8f) {
                                        editor.pan(delta)
                                        ch.consume()
                                    }
                                    lastPos = ch.position
                                }
                            }
                        } while (changes.any { it.pressed })
                        editor.liveStroke = null; editor.liveRevision++
                        if (live != null && !multi && live.isNotEmpty()) {
                            editor.commitLive(live, tool == PhotoTool.ERASER)
                        } else if (!multi && totalMove <= 8f) {
                            val ip = editor.screenToImage(lastPos)
                            val pt = PointF(ip.x, ip.y)
                            when (tool) {
                                PhotoTool.REF -> {
                                    editor.placeRef(pt); SoundFeedback.tick()
                                    haptic.performHapticFeedback(HapticFeedbackType.LongPress)
                                }
                                PhotoTool.MEASURE -> {
                                    editor.placeObj(pt); SoundFeedback.tick()
                                    haptic.performHapticFeedback(HapticFeedbackType.LongPress)
                                }
                                else -> {}
                            }
                        }
                    }
                }
        ) {
            Canvas(Modifier.fillMaxSize()) {
                if (editor.viewSize == IntSize.Zero) return@Canvas
                val s = editor.scale
                val dw = (editor.imgW * s).roundToInt().coerceAtLeast(1)
                val dh = (editor.imgH * s).roundToInt().coerceAtLeast(1)
                val cx = size.width / 2 + editor.offset.x
                val cy = size.height / 2 + editor.offset.y
                val dstOffset = IntOffset((cx - dw / 2f).roundToInt(), (cy - dh / 2f).roundToInt())
                val dstSize = IntSize(dw, dh)
                drawImage(editor.image, dstOffset = dstOffset, dstSize = dstSize, filterQuality = FilterQuality.Medium)
                editor.maskImage?.let {
                    drawImage(it, dstOffset = dstOffset, dstSize = dstSize, filterQuality = FilterQuality.Medium)
                }
                editor.overlayImage?.let {
                    drawImage(it, dstOffset = dstOffset, dstSize = dstSize, filterQuality = FilterQuality.Medium)
                }

                val live = editor.liveStroke
                if (live != null && live.isNotEmpty()) {
                    val erase = editor.tool == PhotoTool.ERASER
                    val col = if (erase) p.surface2 else editor.brushColor
                    val w = editor.brushWidth * minOf(editor.imgW, editor.imgH) * s
                    if (live.size == 1) {
                        drawCircle(col, w / 2, editor.imageToScreen(live[0]))
                    } else {
                        val path = Path().apply {
                            val p0 = editor.imageToScreen(live[0]); moveTo(p0.x, p0.y)
                            for (i in 1 until live.size) {
                                val pi = editor.imageToScreen(live[i]); lineTo(pi.x, pi.y)
                            }
                        }
                        drawPath(path, col, style = DrawStroke(w, cap = StrokeCap.Round, join = StrokeJoin.Round))
                    }
                }

                fun segment(pts: List<PointF>, color: Color, label: String?, dashed: Boolean) {
                    if (pts.isEmpty()) return
                    val sp = pts.map(editor::imageToScreen)
                    sp.forEach { pt ->
                        drawCircle(Color.White, 8.dp.toPx(), pt)
                        drawCircle(color, 6.dp.toPx(), pt)
                    }
                    if (sp.size == 2) {
                        drawLine(
                            color, sp[0], sp[1], 3.dp.toPx(),
                            pathEffect = if (dashed) PathEffect.dashPathEffect(floatArrayOf(14f, 10f), 0f) else null
                        )
                        if (label != null) {
                            val mid = Offset((sp[0].x + sp[1].x) / 2, (sp[0].y + sp[1].y) / 2)
                            val tl = tm.measure(
                                label,
                                TextStyle(
                                    fontFamily = FontFamily.Monospace, fontWeight = FontWeight.Bold,
                                    fontSize = 12.sp, color = p.onLime
                                )
                            )
                            val pad = 6.dp.toPx()
                            val topLeft = Offset(
                                (mid.x - tl.size.width / 2 - pad).coerceIn(4f, size.width - tl.size.width - pad * 2 - 4f),
                                (mid.y - tl.size.height - pad * 3.4f).coerceIn(4f, size.height - tl.size.height - pad * 2 - 4f)
                            )
                            drawRoundRect(
                                color, topLeft,
                                Size(tl.size.width + pad * 2, tl.size.height + pad * 1.4f),
                                CornerRadius(8.dp.toPx())
                            )
                            drawText(tl, topLeft = Offset(topLeft.x + pad, topLeft.y + pad * 0.7f))
                        }
                    }
                }
                segment(
                    editor.refPoints, p.amber,
                    editor.refMeters?.let { "Эталон " + MeasureMath.formatWithUnit(it, settings) } ?: "Эталон: точка 2?",
                    true
                )
                segment(
                    editor.objPoints, p.lime,
                    editor.resultMeters?.let { MeasureMath.formatWithUnit(it, settings) } ?: "Объект: точка 2?",
                    false
                )
            }
            Box(
                Modifier.align(Alignment.TopEnd).padding(10.dp)
                    .clip(RoundedCornerShape(8.dp)).background(Color.Black.copy(alpha = 0.55f))
                    .padding(horizontal = 8.dp, vertical = 4.dp)
            ) { Text("×${"%.1f".format(editor.zoom)}", style = MonoSmall, color = Color.White) }

            val hint = when (editor.tool) {
                PhotoTool.REF -> if (editor.refPoints.size < 2) "Коснитесь двух концов эталона (${editor.refPoints.size}/2)" else "Эталон задан — можно переотметить"
                PhotoTool.MEASURE -> if (editor.objPoints.size < 2) "Коснитесь двух концов объекта (${editor.objPoints.size}/2)" else "Объект отмечен"
                PhotoTool.BRUSH -> "Рисуйте одним пальцем • два пальца — масштаб"
                PhotoTool.ERASER -> "Стирайте разметку • два пальца — масштаб"
            }
            Box(
                Modifier.align(Alignment.BottomCenter).padding(10.dp)
                    .clip(RoundedCornerShape(10.dp)).background(Color.Black.copy(alpha = 0.6f))
                    .padding(horizontal = 12.dp, vertical = 6.dp)
            ) { Text(hint, color = Color.White, fontSize = 12.sp) }
        }

        Column(Modifier.fillMaxWidth().background(p.surface).padding(horizontal = 12.dp, vertical = 10.dp)) {
            Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                ToolChip(Icons.Rounded.CreditCard, "Эталон", editor.tool == PhotoTool.REF, p.amber, Modifier.weight(1f)) { editor.tool = PhotoTool.REF }
                ToolChip(Icons.Rounded.Straighten, "Объект", editor.tool == PhotoTool.MEASURE, p.limeText, Modifier.weight(1f)) { editor.tool = PhotoTool.MEASURE }
                ToolChip(Icons.Rounded.Brush, "Кисть", editor.tool == PhotoTool.BRUSH, p.cyan, Modifier.weight(1f)) { editor.tool = PhotoTool.BRUSH }
                ToolChip(Icons.Rounded.AutoFixNormal, "Ластик", editor.tool == PhotoTool.ERASER, p.magenta, Modifier.weight(1f)) { editor.tool = PhotoTool.ERASER }
                ToolChip(Icons.Rounded.Palette, "Палитра", editor.paletteOpen, p.dim, Modifier.weight(1f)) { editor.paletteOpen = !editor.paletteOpen }
            }
            if (editor.paletteOpen || editor.tool == PhotoTool.BRUSH || editor.tool == PhotoTool.ERASER) {
                Spacer(Modifier.height(10.dp))
                Row(verticalAlignment = Alignment.CenterVertically) {
                    BrushPalette.forEach { c ->
                        Box(
                            Modifier.size(30.dp).clip(CircleShape).background(c)
                                .border(
                                    if (editor.brushColor == c) 3.dp else 1.dp,
                                    if (editor.brushColor == c) p.text else p.outline, CircleShape
                                )
                                .clickable { editor.brushColor = c; editor.tool = PhotoTool.BRUSH }
                        )
                        Spacer(Modifier.width(8.dp))
                    }
                    Spacer(Modifier.weight(1f))
                    Text("толщ.", style = MonoSmall, color = p.dim)
                }
                Slider(
                    value = editor.brushWidth, onValueChange = { editor.brushWidth = it },
                    valueRange = 0.003f..0.04f,
                    colors = SliderDefaults.colors(thumbColor = p.lime, activeTrackColor = p.lime)
                )
            }
            Spacer(Modifier.height(6.dp))
            Row(horizontalArrangement = Arrangement.spacedBy(8.dp), verticalAlignment = Alignment.CenterVertically) {
                IconButton(onClick = editor::undo, enabled = editor.strokes.isNotEmpty()) {
                    Icon(Icons.Rounded.Undo, "Отменить", tint = if (editor.strokes.isNotEmpty()) p.text else p.outline)
                }
                IconButton(onClick = editor::redo) { Icon(Icons.Rounded.Redo, "Повторить", tint = p.dim) }
                IconButton(onClick = editor::clearStrokes, enabled = editor.hasMarkup) {
                    Icon(Icons.Rounded.DeleteSweep, "Очистить разметку", tint = if (editor.hasMarkup) p.danger else p.outline)
                }
                if (editor.refMeters != null) {
                    StatusChip(p.amber, "эт: " + MeasureMath.formatWithUnit(editor.refMeters!!, settings))
                }
                Spacer(Modifier.weight(1f))
                if (editor.refPoints.size == 2 && editor.refMeters == null) {
                    Button(
                        onClick = { editor.showRefDialog = true },
                        colors = ButtonDefaults.buttonColors(containerColor = p.amber, contentColor = p.onLime),
                        shape = RoundedCornerShape(12.dp)
                    ) { Text("Задать длину", fontWeight = FontWeight.Bold, fontSize = 13.sp) }
                }
            }
            val result = editor.resultMeters
            if (result != null) {
                Spacer(Modifier.height(8.dp))
                Column(
                    Modifier.fillMaxWidth().clip(RoundedCornerShape(16.dp)).background(p.surface2)
                        .border(1.dp, p.lime.copy(alpha = 0.4f), RoundedCornerShape(16.dp)).padding(14.dp)
                ) {
                    Text(
                        MeasureMath.format(result, settings.unit, settings.precision) + " " + settings.unit.label,
                        style = ValueStyle.copy(fontSize = 34.sp), color = p.limeText
                    )
                    Text(
                        "ref ${editor.refPx!!.roundToInt()} px • obj ${editor.objPx!!.roundToInt()} px • k = " +
                            "%.3f".format((editor.refMeters!! * 1000) / editor.refPx!!) + " мм/px",
                        style = MonoSmall, color = p.dim
                    )
                    Spacer(Modifier.height(10.dp))
                    Row(horizontalArrangement = Arrangement.spacedBy(10.dp)) {
                        Button(
                            onClick = { vm.save(onSaved) }, enabled = !vm.saving,
                            modifier = Modifier.weight(1f), shape = RoundedCornerShape(14.dp),
                            colors = ButtonDefaults.buttonColors(containerColor = p.lime, contentColor = p.onLime)
                        ) {
                            Icon(Icons.Rounded.Save, null, Modifier.size(18.dp))
                            Spacer(Modifier.width(6.dp)); Text("Сохранить", fontWeight = FontWeight.Bold)
                        }
                        OutlinedButton(
                            onClick = { vm.share(onShare) }, modifier = Modifier.weight(1f),
                            shape = RoundedCornerShape(14.dp)
                        ) {
                            Icon(Icons.Rounded.Share, null, Modifier.size(18.dp), tint = p.cyan)
                            Spacer(Modifier.width(6.dp)); Text("Отправить", color = p.text)
                        }
                    }
                }
            }
        }
    }

    if (editor.showRefDialog) RefLengthDialog(editor, settings)
}

@Composable
private fun ToolChip(
    icon: ImageVector, label: String, active: Boolean, color: Color,
    modifier: Modifier, onClick: () -> Unit
) {
    val p = pal()
    Column(
        modifier.clip(RoundedCornerShape(12.dp))
            .background(if (active) color.copy(alpha = 0.18f) else p.surface2)
            .border(1.dp, if (active) color else p.outline, RoundedCornerShape(12.dp))
            .clickable(onClick = onClick).padding(vertical = 8.dp),
        horizontalAlignment = Alignment.CenterHorizontally
    ) {
        Icon(icon, label, tint = if (active) color else p.dim, modifier = Modifier.size(20.dp))
        Spacer(Modifier.height(3.dp))
        Text(label, fontSize = 10.sp, color = if (active) color else p.dim, fontWeight = FontWeight.SemiBold)
    }
}

@Composable
private fun RefLengthDialog(editor: PhotoEditorState, settings: AppSettings) {
    val p = pal()
    var text by remember { mutableStateOf("") }
    var err by remember { mutableStateOf(false) }
    val presets = listOf(
        "Карта · 85,6 мм" to 0.0856,
        "Монета 10 ₽ · 22 мм" to 0.022,
        "A4 · 297 мм" to 0.297
    )
    AlertDialog(
        onDismissRequest = { editor.showRefDialog = false },
        containerColor = p.surface,
        title = { Text("Длина эталона", color = p.text, fontWeight = FontWeight.Bold) },
        text = {
            Column {
                Text("Расстояние между точками: ${editor.refPx?.roundToInt() ?: 0} px", style = MonoSmall, color = p.dim)
                Spacer(Modifier.height(12.dp))
                OutlinedTextField(
                    value = text, onValueChange = { text = it; err = false },
                    label = { Text("Длина, " + settings.unit.label) },
                    isError = err,
                    keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Decimal),
                    singleLine = true, modifier = Modifier.fillMaxWidth()
                )
                if (err) Text("Введите число больше нуля", color = p.danger, fontSize = 12.sp)
                Spacer(Modifier.height(10.dp))
                presets.forEach { (label, meters) ->
                    AssistChip(
                        onClick = {
                            text = "%.2f".format(MeasureMath.toUnit(meters, settings.unit)).replace('.', ',')
                            err = false
                        },
                        label = { Text(label, fontSize = 12.sp) },
                        modifier = Modifier.padding(bottom = 6.dp)
                    )
                }
            }
        },
        confirmButton = {
            TextButton(onClick = {
                val v = text.replace(',', '.').toDoubleOrNull()
                if (v == null || v <= 0.0) { err = true; return@TextButton }
                editor.refMeters = v / settings.unit.perMeter
                editor.showRefDialog = false
                editor.tool = PhotoTool.MEASURE
                SoundFeedback.tick()
            }) { Text("Применить", color = p.limeText, fontWeight = FontWeight.Bold) }
        },
        dismissButton = {
            TextButton(onClick = { editor.showRefDialog = false }) { Text("Позже", color = p.dim) }
        }
    )
}
'''

FILES[K + "ui/screens/HistoryScreen.kt"] = r'''package com.virtualruler.app.ui.screens

import androidx.compose.foundation.*
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.rounded.*
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.ImageBitmap
import androidx.compose.ui.graphics.asImageBitmap
import androidx.compose.ui.layout.ContentScale
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.lifecycle.ViewModel
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import androidx.lifecycle.viewModelScope
import androidx.lifecycle.viewmodel.compose.viewModel
import com.bumptech.glide.Glide
import com.google.gson.JsonParser
import com.virtualruler.app.data.MeasurementRepository
import com.virtualruler.app.data.SettingsRepository
import com.virtualruler.app.domain.*
import com.virtualruler.app.ui.*
import com.virtualruler.app.ui.theme.MonoSmall
import com.virtualruler.app.ui.theme.pal
import com.virtualruler.app.util.ImageUtils
import com.virtualruler.app.util.SoundFeedback
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.flow.*
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext
import java.io.File
import java.text.SimpleDateFormat
import java.util.Date
import java.util.Locale

enum class HistoryFilter(val label: String) { ALL("Все"), AR("AR"), PHOTO("Фото") }
enum class HistorySort(val label: String) { NEW("Сначала новые"), OLD("Сначала старые"), BIG("По размеру") }

class HistoryViewModel(
    private val repo: MeasurementRepository,
    settingsRepo: SettingsRepository
) : ViewModel() {
    val settings = settingsRepo.flow.stateIn(viewModelScope, SharingStarted.Eagerly, AppSettings())
    val query = MutableStateFlow("")
    val filter = MutableStateFlow(HistoryFilter.ALL)
    val sort = MutableStateFlow(HistorySort.NEW)
    val selection = MutableStateFlow<Set<Long>>(emptySet())
    private val df = SimpleDateFormat("d MMM yyyy, HH:mm", Locale("ru"))

    data class Ui(val items: List<Measurement> = empty(), val total: Int = 0)

    val ui: StateFlow<Ui> =
        combine(repo.items, query, filter, sort, settings) { items, q0, f, s, st ->
            val q = q0.trim().lowercase()
            var list = items.filter { m ->
                (f == HistoryFilter.ALL || m.mode.name == f.name) &&
                    (q.isEmpty() ||
                        MeasureMath.formatWithUnit(m.meters, st).lowercase().contains(q) ||
                        m.note.lowercase().contains(q) ||
                        df.format(Date(m.createdAt)).lowercase().contains(q))
            }
            list = when (s) {
                HistorySort.NEW -> list.sortedByDescending { it.createdAt }
                HistorySort.OLD -> list.sortedBy { it.createdAt }
                HistorySort.BIG -> list.sortedByDescending { it.meters }
            }
            Ui(list, items.size)
        }.stateIn(viewModelScope, SharingStarted.WhileSubscribed(5000), Ui())

    fun toggleSelect(id: Long) {
        selection.value = selection.value.let { if (id in it) it - id else it + id }
    }
    fun clearSelection() { selection.value = emptySet() }

    suspend fun delete(ids: Set<Long>): List<Measurement> {
        val list = ui.value.items.filter { it.id in ids }
        repo.delete(list)
        clearSelection()
        SoundFeedback.remove()
        return list
    }

    suspend fun deleteAll(): List<Measurement> {
        val list = repo.items.first()
        repo.delete(list)
        clearSelection()
        SoundFeedback.remove()
        return list
    }

    suspend fun restore(list: List<Measurement>) = repo.restore(list)
    suspend fun updateNote(m: Measurement, note: String) = repo.updateNote(m, note)
    fun formatDate(ts: Long): String = df.format(Date(ts))
}

@Composable
private fun thumb(path: String?): ImageBitmap? {
    val context = LocalContext.current
    var bmp by remember(path) { mutableStateOf<ImageBitmap?>(null) }
    LaunchedEffect(path) {
        if (path == null) return@LaunchedEffect
        bmp = withContext(Dispatchers.IO) {
            runCatching {
                Glide.with(context.applicationContext).asBitmap().load(path).override(320).submit().get()
            }.getOrNull()?.asImageBitmap()
        }
    }
    return bmp
}

@OptIn(ExperimentalMaterial3Api::class, ExperimentalFoundationApi::class)
@Composable
fun HistoryScreen(onBack: () -> Unit) {
    val vm: HistoryViewModel = viewModel(factory = appViewModel { HistoryViewModel(it.measurements, it.settings) })
    val ui by vm.ui.collectAsStateWithLifecycle()
    val settings by vm.settings.collectAsStateWithLifecycle()
    val query by vm.query.collectAsStateWithLifecycle()
    val filter by vm.filter.collectAsStateWithLifecycle()
    val sort by vm.sort.collectAsStateWithLifecycle()
    val selection by vm.selection.collectAsStateWithLifecycle()
    val p = pal()
    val scope = rememberCoroutineScope()
    val snackbar = remember { SnackbarHostState() }
    val context = LocalContext.current
    var detail by remember { mutableStateOf<Measurement?>(null) }
    var confirmClear by remember { mutableStateOf(false) }
    var sortMenu by remember { mutableStateOf(false) }

    suspend fun deleteWithUndo(ids: Set<Long>) {
        val removed = vm.delete(ids)
        if (removed.isEmpty()) return
        val res = snackbar.showSnackbar(
            if (removed.size == 1) "Замер удалён" else "Удалено: ${removed.size}",
            actionLabel = "Отменить", duration = SnackbarDuration.Long
        )
        if (res == SnackbarResult.ActionPerformed) vm.restore(removed)
    }

    if (confirmClear) {
        ConfirmDialog(
            "Очистить всю историю?", "Будут удалены все ${ui.total} записей. Действие можно отменить сразу после.",
            "Очистить",
            onConfirm = {
                confirmClear = false
                scope.launch {
                    val removed = vm.deleteAll()
                    val res = snackbar.showSnackbar("История очищена", actionLabel = "Отменить", duration = SnackbarDuration.Long)
                    if (res == SnackbarResult.ActionPerformed) vm.restore(removed)
                }
            },
            onDismiss = { confirmClear = false }
        )
    }

    Scaffold(containerColor = p.bg, snackbarHost = { SnackbarHost(snackbar) }) { padding ->
        Column(Modifier.fillMaxSize().padding(padding).statusBarsPadding()) {
            Row(
                Modifier.fillMaxWidth().padding(horizontal = 8.dp, vertical = 4.dp),
                verticalAlignment = Alignment.CenterVertically
            ) {
                if (selection.isNotEmpty()) {
                    IconButton(vm::clearSelection) { Icon(Icons.Rounded.Close, "Снять выделение", tint = p.text) }
                    Text("${selection.size} выбрано", color = p.text, fontWeight = FontWeight.Bold, modifier = Modifier.weight(1f))
                    IconButton(onClick = { scope.launch { deleteWithUndo(selection) } }) {
                        Icon(Icons.Rounded.Delete, "Удалить выбранные", tint = p.danger)
                    }
                } else {
                    IconButton(onBack) { Icon(Icons.Rounded.ArrowBack, "Назад", tint = p.text) }
                    Column(Modifier.weight(1f)) {
                        Text("История измерений", color = p.text, fontWeight = FontWeight.Bold, fontSize = 19.sp)
                        TickStrip(Modifier.width(80.dp), height = 7)
                    }
                    Box {
                        IconButton({ sortMenu = true }) { Icon(Icons.Rounded.Sort, "Сортировка", tint = p.dim) }
                        DropdownMenu(sortMenu, { sortMenu = false }, containerColor = p.surface) {
                            HistorySort.entries.forEach { s ->
                                DropdownMenuItem(
                                    text = { Text(s.label, color = if (s == sort) p.limeText else p.text) },
                                    onClick = { vm.sort.value = s; sortMenu = false }
                                )
                            }
                        }
                    }
                    IconButton({ confirmClear = true }, enabled = ui.total > 0) {
                        Icon(Icons.Rounded.DeleteSweep, "Очистить всё", tint = if (ui.total > 0) p.danger else p.outline)
                    }
                }
            }
            OutlinedTextField(
                value = query, onValueChange = { vm.query.value = it },
                placeholder = { Text("Поиск: значение, заметка, дата…", color = p.dim, fontSize = 14.sp) },
                leadingIcon = { Icon(Icons.Rounded.Search, null, tint = p.dim) },
                trailingIcon = {
                    if (query.isNotEmpty()) IconButton({ vm.query.value = "" }) { Icon(Icons.Rounded.Close, null, tint = p.dim) }
                },
                singleLine = true,
                shape = RoundedCornerShape(14.dp),
                modifier = Modifier.fillMaxWidth().padding(horizontal = 16.dp)
            )
            Row(
                Modifier.padding(horizontal = 16.dp, vertical = 10.dp),
                horizontalArrangement = Arrangement.spacedBy(8.dp)
            ) {
                HistoryFilter.entries.forEach { f ->
                    FilterChip(
                        selected = filter == f, onClick = { vm.filter.value = f },
                        label = { Text(f.label) },
                        colors = FilterChipDefaults.filterChipColors(
                            selectedContainerColor = p.lime, selectedLabelColor = p.onLime
                        )
                    )
                }
                Spacer(Modifier.weight(1f))
                Text("${ui.items.size} / ${ui.total}", style = MonoSmall, color = p.dim,
                    modifier = Modifier.align(Alignment.CenterVertically))
            }

            if (ui.items.isEmpty()) {
                EmptyState(
                    Icons.Rounded.Straighten,
                    if (ui.total == 0) "Пока нет измерений" else "Ничего не найдено",
                    if (ui.total == 0) "Выполните первое измерение в AR или по фотографии — оно появится здесь."
                    else "Попробуйте изменить запрос или фильтр."
                )
            } else {
                LazyColumn(
                    contentPadding = PaddingValues(start = 16.dp, end = 16.dp, bottom = 24.dp),
                    verticalArrangement = Arrangement.spacedBy(10.dp)
                ) {
                    items(ui.items, key = { it.id }) { m ->
                        val selected = m.id in selection
                        val img = thumb(m.imagePath)
                        var menu by remember { mutableStateOf(false) }
                        Row(
                            Modifier.fillMaxWidth()
                                .clip(RoundedCornerShape(16.dp))
                                .background(if (selected) p.lime.copy(alpha = 0.12f) else p.surface)
                                .border(
                                    if (selected) 2.dp else 1.dp,
                                    if (selected) p.lime else p.outline, RoundedCornerShape(16.dp)
                                )
                                .combinedClickable(
                                    onClick = { if (selection.isNotEmpty()) vm.toggleSelect(m.id) else detail = m },
                                    onLongClick = { vm.toggleSelect(m.id) }
                                )
                                .padding(12.dp),
                            verticalAlignment = Alignment.CenterVertically
                        ) {
                            Box(
                                Modifier.size(64.dp).clip(RoundedCornerShape(12.dp)).background(p.surface2),
                                contentAlignment = Alignment.Center
                            ) {
                                if (img != null) Image(img, null, Modifier.fillMaxSize(), contentScale = ContentScale.Crop)
                                else Icon(
                                    if (m.mode == MeasureMode.AR) Icons.Rounded.ViewInAr else Icons.Rounded.PhotoCamera,
                                    null, tint = p.dim
                                )
                            }
                            Spacer(Modifier.width(12.dp))
                            Column(Modifier.weight(1f)) {
                                Text(
                                    MeasureMath.formatWithUnit(m.meters, settings),
                                    color = p.limeText, fontWeight = FontWeight.Bold, fontSize = 19.sp,
                                    fontFamily = FontFamily.Monospace
                                )
                                Text(vm.formatDate(m.createdAt), color = p.dim, fontSize = 12.sp)
                                if (m.note.isNotBlank()) Text(m.note, color = p.dim, fontSize = 12.sp, maxLines = 1)
                            }
                            StatusChip(if (m.mode == MeasureMode.AR) p.cyan else p.amber, m.mode.label)
                            if (selection.isNotEmpty()) {
                                Checkbox(
                                    checked = selected, onCheckedChange = { vm.toggleSelect(m.id) },
                                    colors = CheckboxDefaults.colors(checkedColor = p.lime, checkmarkColor = p.onLime)
                                )
                            } else {
                                Box {
                                    IconButton({ menu = true }) { Icon(Icons.Rounded.MoreVert, "Ещё", tint = p.dim) }
                                    DropdownMenu(menu, { menu = false }, containerColor = p.surface) {
                                        DropdownMenuItem(
                                            text = { Text("Открыть", color = p.text) },
                                            onClick = { menu = false; detail = m }
                                        )
                                        DropdownMenuItem(
                                            text = { Text("Поделиться", color = p.text) },
                                            onClick = {
                                                menu = false
                                                val f = m.imagePath?.let(::File)
                                                runCatching {
                                                    context.startActivity(
                                                        ImageUtils.shareIntent(
                                                            context, f,
                                                            "Виртуальная линейка: ${MeasureMath.formatWithUnit(m.meters, settings)} (${m.mode.label})"
                                                        )
                                                    )
                                                }
                                            }
                                        )
                                        DropdownMenuItem(
                                            text = { Text("Удалить", color = p.danger) },
                                            onClick = { menu = false; scope.launch { deleteWithUndo(setOf(m.id)) } }
                                        )
                                    }
                                }
                            }
                        }
                    }
                }
            }
        }
    }

    if (detail != null) {
        val m = detail!!
        val sheetState = rememberModalBottomSheetState(skipPartiallyExpanded = true)
        ModalBottomSheet(
            onDismissRequest = { detail = null },
            sheetState = sheetState, containerColor = p.surface
        ) {
            val img = thumb(m.imagePath)
            var note by remember(m.id) { mutableStateOf(m.note) }
            Column(
                Modifier.fillMaxWidth().verticalScroll(rememberScrollState())
                    .padding(horizontal = 20.dp).navigationBarsPadding()
            ) {
                if (img != null) {
                    Image(
                        img, null,
                        Modifier.fillMaxWidth().heightIn(max = 320.dp).clip(RoundedCornerShape(16.dp)),
                        contentScale = ContentScale.Fit
                    )
                    Spacer(Modifier.height(14.dp))
                }
                Text(
                    MeasureMath.formatWithUnit(m.meters, settings),
                    color = p.limeText, fontWeight = FontWeight.Bold, fontSize = 34.sp, fontFamily = FontFamily.Monospace
                )
                TickStrip(Modifier.width(140.dp), height = 9)
                Spacer(Modifier.height(8.dp))
                Text(vm.formatDate(m.createdAt) + " • режим " + m.mode.label, color = p.dim, fontSize = 13.sp)
                m.pointsJson?.let { json ->
                    Spacer(Modifier.height(10.dp))
                    Text("ИСХОДНЫЕ ДАННЫЕ", color = p.dim, fontSize = 10.sp, letterSpacing = 2.sp, fontWeight = FontWeight.Bold)
                    Spacer(Modifier.height(4.dp))
                    Text(prettyPoints(json), style = MonoSmall, color = p.text, lineHeight = 18.sp)
                }
                Spacer(Modifier.height(14.dp))
                Row(verticalAlignment = Alignment.CenterVertically) {
                    OutlinedTextField(
                        value = note, onValueChange = { note = it },
                        label = { Text("Заметка") }, singleLine = true,
                        modifier = Modifier.weight(1f), shape = RoundedCornerShape(12.dp)
                    )
                    IconButton(onClick = {
                        scope.launch {
                            vm.updateNote(m, note); detail = null
                            snackbar.showSnackbar("Заметка сохранена")
                        }
                    }) { Icon(Icons.Rounded.Check, "Сохранить заметку", tint = p.limeText) }
                }
                Spacer(Modifier.height(12.dp))
                Row(horizontalArrangement = Arrangement.spacedBy(10.dp)) {
                    Button(
                        onClick = {
                            val f = m.imagePath?.let(::File)
                            runCatching {
                                context.startActivity(
                                    ImageUtils.shareIntent(
                                        context, f,
                                        "Виртуальная линейка: ${MeasureMath.formatWithUnit(m.meters, settings)} (${m.mode.label})"
                                    )
                                )
                            }
                        },
                        modifier = Modifier.weight(1f), shape = RoundedCornerShape(14.dp),
                        colors = ButtonDefaults.buttonColors(containerColor = p.lime, contentColor = p.onLime)
                    ) {
                        Icon(Icons.Rounded.Share, null, Modifier.size(18.dp))
                        Spacer(Modifier.width(6.dp)); Text("Поделиться", fontWeight = FontWeight.Bold)
                    }
                    OutlinedButton(
                        onClick = { detail = null; scope.launch { deleteWithUndo(setOf(m.id)) } },
                        modifier = Modifier.weight(1f), shape = RoundedCornerShape(14.dp)
                    ) {
                        Icon(Icons.Rounded.Delete, null, Modifier.size(18.dp), tint = p.danger)
                        Spacer(Modifier.width(6.dp)); Text("Удалить", color = p.danger)
                    }
                }
                Spacer(Modifier.height(24.dp))
            }
        }
    }
}

private fun prettyPoints(json: String): String = runCatching {
    val o = JsonParser.parseString(json).asJsonObject
    fun pt(key: String): String? {
        val a = o.getAsJsonArray(key) ?: return null
        return if (a.size() == 3 && a[0].isJsonPrimitive)
            "(%.3f; %.3f; %.3f) м".format(a[0].asFloat, a[1].asFloat, a[2].asFloat)
        else a.toString()
    }
    buildString {
        pt("a")?.let { append("Точка A: $it\n") }
        pt("b")?.let { append("Точка B: $it\n") }
        if (o.has("refPx")) {
            append("Эталон: ${o.get("refPx").asFloat.toInt()} px = %.2f мм\n".format(o.get("refMeters").asDouble * 1000))
            append("Объект: ${o.get("objPx").asFloat.toInt()} px")
        }
    }.trim().ifEmpty { json }
}.getOrDefault(json)
'''

FILES[K + "ui/screens/SettingsScreen.kt"] = r'''package com.virtualruler.app.ui.screens

import androidx.compose.foundation.layout.*
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.rounded.*
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.lifecycle.ViewModel
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import androidx.lifecycle.viewModelScope
import androidx.lifecycle.viewmodel.compose.viewModel
import com.virtualruler.app.data.SegmentationRemote
import com.virtualruler.app.data.SettingsRepository
import com.virtualruler.app.domain.*
import com.virtualruler.app.ui.*
import com.virtualruler.app.ui.theme.MonoSmall
import com.virtualruler.app.ui.theme.pal
import com.virtualruler.app.util.SoundFeedback
import kotlinx.coroutines.flow.*
import kotlinx.coroutines.launch

class SettingsViewModel(private val repo: SettingsRepository) : ViewModel() {
    val settings = repo.flow.stateIn(viewModelScope, SharingStarted.Eagerly, AppSettings())

    sealed class Check {
        data object Idle : Check()
        data object Loading : Check()
        data class Ok(val msg: String) : Check()
        data class Err(val msg: String) : Check()
    }

    var check by mutableStateOf<Check>(Check.Idle); private set
    var serverDraft by mutableStateOf<String?>(null)

    fun setUnit(i: Int) = viewModelScope.launch { repo.setUnit(UnitSystem.entries[i]) }
    fun setPrecision(i: Int) = viewModelScope.launch { repo.setPrecision(Precision.entries[i]) }
    fun setTheme(i: Int) = viewModelScope.launch { repo.setTheme(ThemeMode.entries[i]) }
    fun setGrid(v: Boolean) = viewModelScope.launch { repo.setGrid(v) }
    fun setSound(v: Boolean) = viewModelScope.launch {
        repo.setSound(v)
        if (v) { SoundFeedback.enabled = true; SoundFeedback.tick() }
    }
    fun saveServer(url: String) = viewModelScope.launch { repo.setServerUrl(url); check = Check.Idle }

    fun checkServer() {
        val url = serverDraft ?: settings.value.serverUrl
        if (url.isBlank()) { check = Check.Err("Укажите адрес сервера"); return }
        check = Check.Loading
        viewModelScope.launch {
            repo.setServerUrl(url)
            SegmentationRemote.check(url)
                .onSuccess { check = Check.Ok(it) }
                .onFailure { check = Check.Err(it.message ?: "Нет соединения") }
        }
    }
}

@Composable
fun SettingsScreen(onBack: () -> Unit) {
    val vm: SettingsViewModel = viewModel(factory = appViewModel { SettingsViewModel(it.settings) })
    val s by vm.settings.collectAsStateWithLifecycle()
    val p = pal()

    Box(Modifier.fillMaxSize()) {
        GlowBackground(Modifier.fillMaxSize())
        Column(
            Modifier.fillMaxSize().verticalScroll(rememberScrollState())
                .statusBarsPadding().navigationBarsPadding().padding(horizontal = 20.dp),
            verticalArrangement = Arrangement.spacedBy(18.dp)
        ) {
            Row(verticalAlignment = Alignment.CenterVertically) {
                IconButton(onBack) { Icon(Icons.Rounded.ArrowBack, "Назад", tint = p.text) }
                Column {
                    Text("Настройки", color = p.text, fontWeight = FontWeight.Bold, fontSize = 22.sp)
                    TickStrip(Modifier.width(80.dp), height = 8)
                }
            }

            SettingsCard("Единицы измерения") {
                SegmentPicker(UnitSystem.entries.map { it.full }, s.unit.ordinal, vm::setUnit, Modifier.fillMaxWidth())
                Spacer(Modifier.height(8.dp))
                Text("Пример: " + MeasureMath.formatWithUnit(0.8432, s), style = MonoSmall, color = p.limeText)
            }

            SettingsCard("Точность отображения") {
                SegmentPicker(Precision.entries.map { it.label }, s.precision.ordinal, vm::setPrecision, Modifier.fillMaxWidth())
                Spacer(Modifier.height(8.dp))
                InfoNote("Округление влияет только на представление числа и не повышает точность самого измерения.")
            }

            SettingsCard("Отображение") {
                Text("Тема оформления", color = p.dim, fontSize = 13.sp)
                Spacer(Modifier.height(8.dp))
                SegmentPicker(ThemeMode.entries.map { it.label }, s.theme.ordinal, vm::setTheme, Modifier.fillMaxWidth())
                Spacer(Modifier.height(12.dp))
                SwitchRow("Сетка плоскостей в AR по умолчанию", s.showGrid, vm::setGrid)
                SwitchRow("Звуковой отклик (точки, сохранение)", s.sound, vm::setSound)
            }

            SettingsCard("Нейросервер сегментации · бета") {
                InfoNote(
                    "Опционально: свой сервер для автоконтура по фото (см. README, папка server/). " +
                        "Контракт: GET /health, POST /segment (multipart image → PNG-маска). " +
                        "Без сервера фото-режим полностью работает вручную."
                )
                Spacer(Modifier.height(10.dp))
                OutlinedTextField(
                    value = vm.serverDraft ?: s.serverUrl,
                    onValueChange = { vm.serverDraft = it },
                    label = { Text("Адрес, напр. https://xxxx.ngrok-free.app") },
                    singleLine = true, modifier = Modifier.fillMaxWidth(),
                    shape = RoundedCornerShape(12.dp)
                )
                Spacer(Modifier.height(10.dp))
                Button(
                    onClick = vm::checkServer,
                    enabled = vm.check !is SettingsViewModel.Check.Loading,
                    colors = ButtonDefaults.buttonColors(containerColor = p.cyan, contentColor = p.onLime),
                    shape = RoundedCornerShape(12.dp)
                ) {
                    if (vm.check is SettingsViewModel.Check.Loading)
                        CircularProgressIndicator(Modifier.size(16.dp), color = p.onLime, strokeWidth = 2.dp)
                    else Icon(Icons.Rounded.Dns, null, Modifier.size(18.dp))
                    Spacer(Modifier.width(8.dp))
                    Text("Сохранить и проверить", fontWeight = FontWeight.Bold, fontSize = 13.sp)
                }
                Spacer(Modifier.height(8.dp))
                when (val c = vm.check) {
                    is SettingsViewModel.Check.Ok -> StatusChip(p.success, c.msg)
                    is SettingsViewModel.Check.Err -> StatusChip(p.danger, c.msg)
                    else -> if (s.serverUrl.isNotBlank()) StatusChip(p.cyan, "Сохранён: " + s.serverUrl)
                }
            }

            SettingsCard("О приложении") {
                Text("Виртуальная линейка v1.0.0", color = p.text, fontWeight = FontWeight.SemiBold)
                Spacer(Modifier.height(6.dp))
                InfoNote(
                    "Kotlin • Jetpack Compose • ARCore • Room • DataStore • Retrofit • Glide. " +
                        "Архитектура MVVM, слои data / domain / presentation. " +
                        "Инструмент предварительных бытовых измерений; фактическая точность " +
                        "требует экспериментальной проверки по методике MAE / относительной погрешности."
                )
            }
            Spacer(Modifier.height(20.dp))
        }
    }
}

@Composable
private fun SettingsCard(title: String, content: @Composable ColumnScope.() -> Unit) {
    val p = pal()
    Column(
        Modifier.fillMaxWidth().clip(RoundedCornerShape(18.dp)).background(p.surface).padding(16.dp)
    ) {
        SectionHeader(title)
        Spacer(Modifier.height(12.dp))
        content()
    }
}

@Composable
private fun SwitchRow(label: String, value: Boolean, onChange: (Boolean) -> Unit) {
    val p = pal()
    Row(Modifier.fillMaxWidth(), verticalAlignment = Alignment.CenterVertically) {
        Text(label, color = p.text, fontSize = 14.sp, modifier = Modifier.weight(1f))
        Switch(
            checked = value, onCheckedChange = onChange,
            colors = SwitchDefaults.colors(
                checkedThumbColor = p.onLime, checkedTrackColor = p.lime,
                uncheckedThumbColor = p.dim, uncheckedTrackColor = p.surface2
            )
        )
    }
}
'''

FILES["server/app.py"] = r'''# pip install fastapi uvicorn pillow python-multipart numpy
# Запуск:  uvicorn app:app --host 0.0.0.0 --port 8000
# Туннель: ngrok http 8000   -> адрес вставьте в Настройки приложения
#
# Черновая маска: Otsu-порог по яркости (заготовка под нейросетевую сегментацию).
import io
import numpy as np
from fastapi import FastAPI, File, UploadFile
from fastapi.responses import Response
from PIL import Image

app = FastAPI()


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/segment")
async def segment(image: UploadFile = File(...)):
    img = Image.open(io.BytesIO(await image.read())).convert("L")
    img.thumbnail((1024, 1024))
    a = np.asarray(img, dtype=np.uint8)
    hist = np.bincount(a.ravel(), minlength=256).astype(float)
    total = a.size
    sum_all = np.dot(np.arange(256), hist)
    sum_b = w_b = 0.0
    best_t, best_var = 127, -1.0
    for t in range(256):
        w_b += hist[t]
        if w_b == 0:
            continue
        w_f = total - w_b
        if w_f == 0:
            break
        sum_b += t * hist[t]
        m_b = sum_b / w_b
        m_f = (sum_all - sum_b) / w_f
        var = w_b * w_f * (m_b - m_f) ** 2
        if var > best_var:
            best_var, best_t = var, t
    mask = (a < best_t).astype(np.uint8) * 255  # объект темнее фона
    out = io.BytesIO()
    Image.fromarray(mask).save(out, format="PNG")
    return Response(content=out.getvalue(), media_type="image/png")
'''

FILES["README.md"] = r'''# Виртуальная линейка (Android, ARCore)

Приложение измерения расстояний по статье: AR-режим (2 точки, hit-test, евклидово расстояние),
фото-режим (эталон + кисть/ластик/палитра), история (Room), настройки (мм/см/дюймы, точность, тема).

Стек: Kotlin 1.9.24, Jetpack Compose (BOM 2024.06.00), AGP 8.5.2, Gradle 8.7, JDK 17,
ARCore 1.45, Room 2.6.1 (KSP), DataStore 1.1.1, Retrofit 2.11, Glide 4.16. minSdk 26, target/compile 34.

## Сборка APK полностью онлайн (без Android Studio)

1. Зарегистрируйтесь на https://github.com и создайте репозиторий: **New repository** → имя `VirtualRuler` → **Create**.
2. На странице пустого репозитория нажмите ссылку **uploading an existing file**.
3. Перетащите в окно загрузки **содержимое папки VirtualRuler** (`.github`, `app`, `server`, `*.kts`,
   `gradle.properties`, `README.md`). GitHub сохраняет структуру папок.
   Важно: папка `.github/workflows` должна попасть в репозиторий. Если браузер её скрыл — создайте файл
   вручную: **Add file → Create new file**, имя `.github/workflows/android.yml`, вставьте содержимое.
4. Нажмите **Commit changes**.
5. Откройте вкладку **Actions** → workflow **Android CI — build APK** (запускается автоматически;
   можно запустить вручную: **Run workflow**).
6. Дождитесь зелёной галочки (~5–10 минут).
7. Внизу страницы запуска, в разделе **Artifacts**, скачайте **VirtualRuler-APK** (zip).
8. Распакуйте `app-debug.apk`, перекиньте на телефон и откройте файл. Разрешите «Установку из
   неизвестных источников». Debug-APK подписан автоматическим debug-ключом — устанавливается сразу.

Лимиты: для публичных репозиториев Actions бесплатен; для приватных — 2000 минут/мес на Free-плане.

## Тестирование

- **AR-режим**: только физическое устройство с поддержкой ARCore
  (список: https://developers.google.com/ar/devices). При первом запуске приложение само предложит
  установить «Google Play Services for AR» и запросит камеру.
  Наведите на поверхность → дождитесь зелёного прицела → «Поставить точку A» → переведите прицел
  (виден янтарный предпросмотр «≈») → «Поставить точку B» → Сохранить/Отправить.
  Тап по экрану тоже ставит точку. Верхняя панель: звук, вспышка, сетка плоскостей, смена единиц.
- **Фото-режим**: работает на любом устройстве и на эмуляторе. Галерея/снимок → инструмент «Эталон»
  (2 точки + длина, есть пресеты карты/монеты/A4) → «Объект» (2 точки) → результат → Сохранить.
  Кисть/ластик/палитра — разметка; два пальца — зум и панорамирование.
- **История**: поиск, фильтры Все/AR/Фото, сортировка, долгий тап — мультивыбор, удаление с «Отменить»,
  карточка деталей с исходными координатами и заметкой.
- **Настройки** применяются мгновенно и переживают перезапуск (DataStore).

## Локальная сборка (альтернатива)

Нужны JDK 17, Android SDK (platform 34, build-tools 34.0.0) и Gradle 8.7:

```bash
gradle :app:assembleDebug
# APK: app/build/outputs/apk/debug/app-debug.apk
'''

def main():
    written = 0
    total_bytes = 0
    for rel, content in FILES.items():
        path = os.path.join(ROOT, rel)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        data = content.lstrip("\n")
        with open(path, "w", encoding="utf-8", newline="\n") as f:
            f.write(data)
            written += 1
            total_bytes += len(data.encode("utf-8"))

    empty = [rel for rel, c in FILES.items() if not c.strip()]
    if empty:
        raise SystemExit("Пустые файлы: " + ", ".join(empty))

    required = [
        ".github/workflows/android.yml",
        "settings.gradle.kts",
        "app/build.gradle.kts",
        "app/src/main/AndroidManifest.xml",
    ]
    for r in required:
        if r not in FILES:
            raise SystemExit("Отсутствует критический файл: " + r)

    with zipfile.ZipFile(ZIP_NAME, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for rel in sorted(FILES):
            z.write(os.path.join(ROOT, rel), arcname=f"{ROOT}/{rel}")

    with open(ZIP_NAME, "rb") as f:
        blob = f.read()

    print(f"Файлов создано: {written}  |  исходников: {total_bytes/1024:.1f} КБ")
    print(f"Архив: {ZIP_NAME}  |  {len(blob)/1024:.1f} КБ")
    print("SHA256:", hashlib.sha256(blob).hexdigest())
    print("\nСтруктура:")
    for rel in sorted(FILES):
        print("  " + ROOT + "/" + rel)
    print("\nДальше: загрузите содержимое папки VirtualRuler в репозиторий GitHub →")
    print("Actions → Android CI → Artifacts → VirtualRuler-APK → app-debug.apk")


main()