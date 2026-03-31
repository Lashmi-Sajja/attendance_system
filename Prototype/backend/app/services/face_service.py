# app/services/face_service.py
"""
InsightFace buffalo_l singleton.

Usage:
    embedding = extract_embedding(image_bytes)  # returns List[float] of length 512, or raises

The model is loaded once at first call and reused for all subsequent requests.
Images are never written to disk — bytes are decoded in memory and discarded immediately.
"""

import threading
from typing import List

import cv2
import numpy as np
from insightface.app import FaceAnalysis

_lock = threading.Lock()
_app: FaceAnalysis | None = None


def _get_app() -> FaceAnalysis:
    global _app
    if _app is None:
        with _lock:
            if _app is None:
                app = FaceAnalysis(name="buffalo_l", allowed_modules=["detection", "recognition"])
                app.prepare(ctx_id=-1, det_thresh=0.5, det_size=(640, 640))
                _app = app
    return _app


def extract_embedding(image_bytes: bytes) -> List[float]:
    """
    Decode image_bytes (JPEG/PNG), detect the largest face, return its 512-dim embedding.

    Raises:
        ValueError: if no face is detected or bytes cannot be decoded.
    """
    nparr = np.frombuffer(image_bytes, np.uint8)
    img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
    if img is None:
        raise ValueError("Could not decode image — invalid or corrupt bytes")

    app = _get_app()
    faces = app.get(img)

    if not faces:
        raise ValueError("No face detected in image")

    # Pick the largest face by bounding-box area to handle edge cases
    # where background faces are detected alongside the subject.
    best = max(faces, key=lambda f: (f.bbox[2] - f.bbox[0]) * (f.bbox[3] - f.bbox[1]))
    return best.embedding.tolist()
