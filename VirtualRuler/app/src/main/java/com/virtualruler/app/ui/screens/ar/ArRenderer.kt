package com.virtualruler.app.ui.screens.ar

import android.app.Activity
import android.graphics.PointF
import android.opengl.GLES20
import android.opengl.GLSurfaceView
import android.opengl.Matrix
import android.os.Handler
import android.os.Looper
import com.google.ar.core.*
import com.google.ar.core.exceptions.CameraNotAvailableException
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

    private fun trackingHint(r: TrackingFailureReason?): String = when (r) {
        TrackingFailureReason.INSUFFICIENT_LIGHT -> "Недостаточно света — включите вспышку или освещение"
        TrackingFailureReason.EXCESSIVE_MOTION -> "Слишком быстрое движение — перемещайте телефон медленнее"
        TrackingFailureReason.INSUFFICIENT_FEATURES -> "Мало визуальных деталей — наведите на текстурированную поверхность"
        TrackingFailureReason.CAMERA_UNAVAILABLE -> "Камера недоступна"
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
