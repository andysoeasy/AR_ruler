# pip install fastapi uvicorn pillow python-multipart numpy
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
