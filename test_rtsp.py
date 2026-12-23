"""
Test RTSP connection with TP-Link Tapo C200/C210.
Put your camera's address in camera.txt first (see below).
Press 'q' to quit.
"""

import os
# Force RTSP over TCP before OpenCV/FFMPEG loads (Tapo drops frames over UDP).
os.environ.setdefault("OPENCV_FFMPEG_CAPTURE_OPTIONS", "rtsp_transport;tcp")

import cv2
import sys
import time

sys.path.insert(0, os.path.dirname(__file__))

from backend.realtime_detector import RealtimeDetector

# ============================================================
#  YOUR CAMERA'S ADDRESS goes in a file called camera.txt, next to this one.
#  It holds a password, and Git ignores that file, so it never gets uploaded.
#  One line:  rtsp://USERNAME:PASSWORD@CAMERA_IP:554/stream2
#  - stream1 = high quality
#  - stream2 = low quality (better for AI processing)
# ============================================================
def camera_address():
    """Read the camera's address from the RTSP_URL setting or from camera.txt."""
    address = os.environ.get("RTSP_URL", "").strip()
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "camera.txt")
    if not address and os.path.exists(path):
        with open(path, encoding="utf-8-sig") as f:
            address = f.read().strip()
    if not address:
        print("[ERROR] No camera address yet.")
        print("Make a file called camera.txt next to test_rtsp.py, with one line:")
        print("  rtsp://USERNAME:PASSWORD@CAMERA_IP:554/stream2")
        sys.exit(1)
    return address


def open_stream(url):
    """Open the RTSP stream with the FFMPEG backend and a 1-frame buffer."""
    cap = cv2.VideoCapture(url, cv2.CAP_FFMPEG)
    if not cap or not cap.isOpened():
        if cap:
            cap.release()
        return None
    try:
        cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
    except Exception:
        pass
    return cap


def main():
    url = camera_address()
    print("=" * 50)
    print("  SentinelAI - RTSP Camera Test")
    print(f"  Connecting to: {url.split('@')[-1]}")  # never show the login on screen
    print("  Press 'q' to quit")
    print("=" * 50)

    detector = RealtimeDetector(
        camera_location={"lat": 3.1466, "lon": 101.7108}
    )

    cap = open_stream(url)
    if cap is None:
        print("[ERROR] Cannot connect to RTSP stream.")
        print("Check:")
        print("  1. Camera is on and connected to WiFi")
        print("  2. RTSP is enabled in Tapo app")
        print("  3. IP address is correct")
        print("  4. Username/password are correct")
        print("  5. The same URL works in VLC first")
        return

    print("[OK] RTSP stream connected. Running AI detection...")

    consecutive_failures = 0
    MAX_FAILURES = 30  # ~1s of dropped frames before reconnecting

    while True:
        ret, frame = cap.read()

        if not ret or frame is None:
            consecutive_failures += 1
            if consecutive_failures < MAX_FAILURES:
                time.sleep(0.03)
                continue
            print("[WARN] Stream lost. Reconnecting...")
            cap.release()
            cap = None
            attempts = 0
            while cap is None:
                cap = open_stream(url)
                if cap is None:
                    attempts += 1
                    backoff = min(2 + attempts * 2, 15)
                    print(f"[WARN] Reconnect {attempts} failed. Retrying in {backoff}s...")
                    time.sleep(backoff)
            print("[OK] Reconnected.")
            consecutive_failures = 0
            continue

        consecutive_failures = 0

        annotated, events = detector.process_frame(frame)

        for event in events:
            print(f"  [EVENT] {event['event_type']} "
                  f"({event['confidence_score']:.0%}) "
                  f"- {event.get('details', '')}")

        cv2.imshow("SentinelAI - RTSP CCTV", annotated)

        if cv2.waitKey(1) & 0xFF == ord("q"):
            break

    if cap is not None:
        cap.release()
    cv2.destroyAllWindows()
    print(f"\n[DONE] Total events: {len(detector.detected_events)}")


if __name__ == "__main__":
    main()
