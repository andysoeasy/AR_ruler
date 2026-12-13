package com.virtualruler.app.data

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
