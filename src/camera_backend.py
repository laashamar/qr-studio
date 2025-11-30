# src/camera_backend.py

"""
Backend module for camera handling.
Provides a thread-safe CameraStream class for non-blocking I/O.
"""

import sys
import threading

import cv2

from src import config


class CameraStream:
    """
    Handles threaded video capturing to prevent I/O blocking.
    On Windows, forces cv2.CAP_DSHOW for faster initialization.
    """

    def __init__(
        self,
        src: int,
        width: int = config.CAMERA_DEFAULT_WIDTH,
        height: int = config.CAMERA_DEFAULT_HEIGHT,
    ):
        self.src = src
        # Force DirectShow on Windows for better hot-plug performance
        backend = cv2.CAP_DSHOW if sys.platform == "win32" else cv2.CAP_ANY
        self.stream = cv2.VideoCapture(src, backend)

        # Set resolution (critical for DSHOW to avoid default low-res)
        self.stream.set(cv2.CAP_PROP_FRAME_WIDTH, width)
        self.stream.set(cv2.CAP_PROP_FRAME_HEIGHT, height)

        self.grabbed, self.frame = self.stream.read()
        self.stopped = False
        self.lock = threading.Lock()
        self.thread = threading.Thread(target=self.update, args=(), daemon=True)

    def start(self):
        """Starts the thread to read frames from the video stream."""
        if self.stream.isOpened():
            self.thread.start()
        return self

    def update(self):
        """Thread loop: continuously reads the next available frame."""
        while not self.stopped:
            grabbed, frame = self.stream.read()
            with self.lock:
                self.grabbed = grabbed
                self.frame = frame

            if not grabbed:
                # If stream fails, exit loop immediately.
                # Do NOT call self.stop() here to avoid deadlocking on thread.join()
                self.stopped = True
                break

        # Ensure stream is released when thread exits
        self.stream.release()

    def read(self):
        """Returns the most recent frame thread-safely."""
        with self.lock:
            return self.grabbed, self.frame

    def stop(self):
        """Stops the thread and releases resources."""
        self.stopped = True
        if self.thread.is_alive():
            self.thread.join()
        self.stream.release()

    def is_opened(self) -> bool:
        return self.stream.isOpened()
