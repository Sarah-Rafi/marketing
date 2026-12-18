"""Offline face swap: put the face from a photo onto the main face in every video frame.

Usage: ~/.venvs/faceswap/bin/python -I swap.py SRC_VIDEO FACE_PHOTO OUT_VIDEO
Models live in ~/.cache/faceswap-models (YuNet detector, ArcFace w600k_r50, inswapper_128 fp16).
Nothing is uploaded; the source audio is copied through untouched.
"""
import os, subprocess, sys
import cv2, numpy as np, onnx, onnxruntime as ort
from onnx import numpy_helper

MODELS = os.path.expanduser("~/.cache/faceswap-models")
# ArcFace 112-px five-point template: eye L, eye R, nose, mouth L, mouth R (image left/right)
ARC = np.array([[38.2946, 51.6963], [73.5318, 51.5014], [56.0252, 71.7366],
                [41.5493, 92.3655], [70.7299, 92.2041]], np.float32)


def landmarks(det, img):
    h, w = img.shape[:2]
    det.setInputSize((w, h))
    _, faces = det.detect(img)
    if faces is None:
        return None
    f = max(faces, key=lambda f: f[2] * f[3])  # largest face = the main character
    return f[4:14].reshape(5, 2).astype(np.float32)


def align(img, lmk, size):
    m, _ = cv2.estimateAffinePartial2D(lmk, ARC * (size / 112), method=cv2.LMEDS)
    return cv2.warpAffine(img, m, (size, size), borderValue=0), m


def main(src_video, photo, out_video):
    det = cv2.FaceDetectorYN.create(f"{MODELS}/face_detection_yunet_2023mar.onnx", "", (320, 320), 0.5, 0.3, 50)
    cpu = ["CPUExecutionProvider"]
    arc = ort.InferenceSession(f"{MODELS}/arcface_w600k_r50.onnx", providers=cpu)
    swap_path = f"{MODELS}/inswapper_128_fp16.onnx"
    swapper = ort.InferenceSession(swap_path, providers=cpu)

    # identity of the new character
    src = cv2.imread(photo)
    lmk = landmarks(det, src)
    if lmk is None:
        sys.exit(f"no face found in {photo}")
    crop, _ = align(src, lmk, 112)
    emb = arc.run(None, {arc.get_inputs()[0].name: cv2.dnn.blobFromImage(
        crop, 1 / 127.5, (112, 112), (127.5, 127.5, 127.5), swapRB=True)})[0][0]
    emap = numpy_helper.to_array(onnx.load(swap_path).graph.initializer[-1]).astype(np.float32)
    assert emap.shape == (512, 512), emap.shape
    latent = (emb / np.linalg.norm(emb)) @ emap
    latent = (latent / np.linalg.norm(latent)).reshape(1, -1)

    ins = {i.name: i.type for i in swapper.get_inputs()}
    dt = lambda name: np.float16 if ins[name] == "tensor(float16)" else np.float32

    # soft-edged paste mask in the 128-px crop space
    mask128 = np.zeros((128, 128), np.float32)
    mask128[10:-10, 10:-10] = 1
    mask128 = cv2.GaussianBlur(mask128, (0, 0), 5)

    cap = cv2.VideoCapture(src_video)
    fps = cap.get(cv2.CAP_PROP_FPS)
    w, h = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)), int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    enc = subprocess.Popen(
        ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{w}x{h}",
         "-r", f"{fps}", "-i", "-", "-i", src_video, "-map", "0:v", "-map", "1:a?",
         "-c:v", "libx264", "-crf", "16", "-preset", "slow", "-pix_fmt", "yuv420p",
         "-c:a", "copy", "-shortest", out_video], stdin=subprocess.PIPE)

    total = swapped = 0
    while True:
        ok, frame = cap.read()
        if not ok:
            break
        total += 1
        lmk = landmarks(det, frame)
        if lmk is not None:
            crop, m = align(frame, lmk, 128)
            blob = cv2.dnn.blobFromImage(crop, 1 / 255, (128, 128), (0, 0, 0), swapRB=True)
            pred = swapper.run(None, {"target": blob.astype(dt("target")), "source": latent.astype(dt("source"))})[0]
            fake = cv2.cvtColor((np.clip(pred[0].transpose(1, 2, 0), 0, 1) * 255).astype(np.uint8), cv2.COLOR_RGB2BGR)
            im = cv2.invertAffineTransform(m)
            fake = cv2.warpAffine(fake, im, (w, h), borderValue=0).astype(np.float32)
            a = cv2.warpAffine(mask128, im, (w, h), borderValue=0)[..., None]
            frame = (a * fake + (1 - a) * frame).astype(np.uint8)
            swapped += 1
        enc.stdin.write(frame.tobytes())
    enc.stdin.close()
    if enc.wait():
        sys.exit("ffmpeg encode failed")
    print(f"swapped {swapped}/{total} frames -> {out_video}")


if __name__ == "__main__":
    main(*sys.argv[1:4])
