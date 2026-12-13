"""Encoders de vídeo (NVENC, QSV, VAAPI, CPU) y su detección."""
import os
from .system import FFMPEG, IS_WINDOWS, run


# ---------------------------------------------------------------- encoders
def encoder_name(kind, codec):
    base = "h264" if codec == "h264" else "hevc"
    return {"nvenc": f"{base}_nvenc", "qsv": f"{base}_qsv", "vaapi": f"{base}_vaapi", "cpu": "libx264" if base == "h264" else "libx265"}[kind]


VAAPI_DEVICE = os.environ.get("VAAPI_DEVICE", "/dev/dri/renderD128")


def encoder_args(kind, codec, cq, crf):
    """Ajustes elegidos con pruebas VMAF en las películas reales (ver README)."""
    name = encoder_name(kind, codec)
    ten = codec == "hevc10"   # 10 bits: menos peso con la misma calidad y conserva el HDR
    if kind == "nvenc":
        return ["-c:v", name, "-pix_fmt", "p010le" if ten else "yuv420p", "-rc:v", "vbr", "-cq:v", str(cq),
                "-b:v", "0", "-preset", "p5"]
    if kind == "qsv":
        return ["-c:v", name, "-pix_fmt", "p010le" if ten else "nv12", "-global_quality", str(cq), "-preset", "medium"]
    if kind == "vaapi":   # Linux con gráfica AMD o Intel
        return ["-init_hw_device", f"vaapi=va:{VAAPI_DEVICE}", "-filter_hw_device", "va",
                "-vf", f"format={'p010' if ten else 'nv12'},hwupload", "-c:v", name, "-rc_mode", "CQP", "-qp", str(cq)]
    return ["-c:v", name, "-pix_fmt", "yuv420p10le" if ten else "yuv420p", "-crf", str(crf), "-preset", "medium"]


def encoder_works(kind, codec):
    ok, _ = run([FFMPEG, "-hide_banner", "-loglevel", "error", "-f", "lavfi", "-i", "color=c=black:s=1280x720:d=1",
                 "-frames:v", "1", "-an", *encoder_args(kind, codec, 24, 23), "-f", "null", "-"])
    return ok


def detect_encoders(preferred, codec):
    """Devuelve la cadena de encoders a probar, en orden (igual que el fallback del script)."""
    if preferred == "cpu":
        return ["cpu"]
    gpu = ["nvenc", "qsv"] if IS_WINDOWS else ["nvenc", "vaapi", "qsv"]
    order = {"auto": gpu, "nvenc": gpu, "qsv": ["qsv"] + [k for k in gpu if k != "qsv"],
             "vaapi": ["vaapi"] + [k for k in gpu if k != "vaapi"]}.get(preferred, gpu) + ["cpu"]
    return [k for k in order if k == "cpu" or encoder_works(k, codec)]


def gpu_name():
    ok, out = run(["nvidia-smi", "--query-gpu=name", "--format=csv,noheader"], capture=True)
    if ok and out.strip():
        return out.strip().splitlines()[0]
    return ""
