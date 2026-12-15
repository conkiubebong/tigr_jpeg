# Generates the 1920x1080 fixtures (work/bench.jpg, work/bench.rgb) and prints PIL / OpenCV timings (best of 5, ms).
#   python tests/bench_ref.py
import os, sys, time, io
import numpy as np, cv2
from PIL import Image
here = os.path.dirname(os.path.abspath(__file__)); work = os.path.join(os.path.dirname(here), "work")
os.makedirs(work, exist_ok=True)
rng = np.random.default_rng(7)
small = rng.integers(0, 256, (54, 96, 3), dtype=np.uint8)
img = cv2.resize(small, (1920, 1080), interpolation=cv2.INTER_CUBIC).astype(np.int16)
img += rng.integers(-12, 13, img.shape, dtype=np.int16)
img[:, :, 0] += (np.arange(1920) // 12).astype(np.int16)[None, :]
img = np.clip(img, 0, 255).astype(np.uint8)
Image.fromarray(img).save(os.path.join(work, "bench.jpg"), quality=85, subsampling=2)
Image.fromarray(img).save(os.path.join(work, "bench_p.jpg"), quality=85, subsampling=2, progressive=True)
open(os.path.join(work, "bench.rgb"), "wb").write(img.tobytes())
def best(f, n=5):
    r = 1e9
    for _ in range(n):
        t = time.perf_counter(); f(); r = min(r, time.perf_counter() - t)
    return round(r * 1000, 1)
data = open(os.path.join(work, "bench.jpg"), "rb").read()
pdata = open(os.path.join(work, "bench_p.jpg"), "rb").read()
def pil_dec(d): 
    return lambda: Image.open(io.BytesIO(d)).convert("RGB").load()
bgr = np.ascontiguousarray(img[:, :, ::-1])
pil = Image.fromarray(img)
def pil_enc(sub):
    def f():
        b = io.BytesIO(); pil.save(b, "JPEG", quality=85, subsampling=sub)
    return f
print("REF jpeg_decode_baseline_pil", best(pil_dec(data)))
print("REF jpeg_decode_baseline_cv2", best(lambda: cv2.imdecode(np.frombuffer(data, np.uint8), cv2.IMREAD_COLOR)))
print("REF jpeg_decode_progressive_pil", best(pil_dec(pdata)))
print("REF jpeg_decode_progressive_cv2", best(lambda: cv2.imdecode(np.frombuffer(pdata, np.uint8), cv2.IMREAD_COLOR)))
print("REF jpeg_encode_420_pil", best(pil_enc(2)))
print("REF jpeg_encode_444_pil", best(pil_enc(0)))
print("REF jpeg_encode_cv2", best(lambda: cv2.imencode(".jpg", bgr, [cv2.IMWRITE_JPEG_QUALITY, 85])))
