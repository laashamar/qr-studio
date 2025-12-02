# tests/diagnose_camera.py

"""
Camera Diagnostic Tool for QR Studio.
This script runs independently of the main application to test hardware,
drivers, and image processing logic.

Features:
- Multi-threaded I/O: Decouples frame reading from processing.
- DirectShow (Windows): Optimizes device discovery speed.
- Hot-plug support: Detects connections/disconnections dynamically.
- CLI Configuration: runtime adjustments via arguments.
"""

import argparse
import logging
import sys
import time
from pathlib import Path

# --- Architecture & Design: Path Setup ---
PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

try:
    from src import config, vision  # noqa: E402
    from src.camera.stream import CameraStream  # UPDATED IMPORT
except ImportError as e:
    print(f"Critical Error: Could not import application modules. {e}")
    sys.exit(1)

# --- Configuration: Logging ---
# Use config for filename
LOG_FILENAME = config.LOG_DIR / config.DIAGNOSTIC_LOG_FILENAME
LOG_FILENAME.parent.mkdir(parents=True, exist_ok=True)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - [CAMERA_DIAGNOSE] - %(levelname)s - %(message)s",
    handlers=[
        logging.FileHandler(LOG_FILENAME, mode="w", encoding="utf-8"),
        logging.StreamHandler(sys.stdout),
    ],
)
logger = logging.getLogger(__name__)


def parse_arguments() -> argparse.Namespace:
    """Parses command line arguments for runtime configuration."""
    parser = argparse.ArgumentParser(description="QR Studio Camera Diagnostic Tool")

    parser.add_argument(
        "--max-cameras",
        type=int,
        default=config.MAX_CAMERA_INDEX_CHECK,
        help=f"Maximum camera index to scan (default: {config.MAX_CAMERA_INDEX_CHECK})",
    )
    parser.add_argument(
        "--interval",
        type=float,
        default=2.0,
        help="Scan interval in seconds (default: 2.0)",
    )
    parser.add_argument(
        "--width",
        type=int,
        default=config.CAMERA_DEFAULT_WIDTH,
        help=f"Camera width resolution (default: {config.CAMERA_DEFAULT_WIDTH})",
    )
    parser.add_argument(
        "--height",
        type=int,
        default=config.CAMERA_DEFAULT_HEIGHT,
        help=f"Camera height resolution (default: {config.CAMERA_DEFAULT_HEIGHT})",
    )
    parser.add_argument("--debug", action="store_true", help="Enable debug logging")

    return parser.parse_args()


def main():
    """
    Main orchestration loop.
    Manages discovery (main thread) and analysis (using worker threads).
    """
    args = parse_arguments()

    if args.debug:
        logger.setLevel(logging.DEBUG)

    logger.info("--- Starting Camera Diagnostic Tool ---")
    logger.info(f"Config: Max Index={args.max_cameras}, Interval={args.interval}s")
    logger.info(f"Resolution: {args.width}x{args.height}")
    logger.info(
        f"Backend: {'DirectShow (Windows)' if sys.platform == 'win32' else 'Auto'}"
    )
    logger.info("Press CTRL+C to exit.")

    # Track active CameraStream objects: {index: CameraStream}
    active_streams: dict[int, CameraStream] = {}
    last_scan_time = 0.0

    try:
        while True:
            current_time = time.time()

            # --- Phase 1: Scan for new cameras (Discovery) ---
            if current_time - last_scan_time > args.interval:
                logger.debug("Scanning for new devices...")

                for i in range(args.max_cameras + 1):
                    if i not in active_streams:
                        # Attempt to initialize stream
                        # Note: Initialization is still blocking, but DSHOW is faster
                        try:
                            stream = CameraStream(i, args.width, args.height)
                            if stream.is_opened():
                                stream.start()
                                ret, _ = stream.read()
                                if ret:
                                    logger.info(f"🟢 CAMERA CONNECTED: Index {i}")
                                    active_streams[i] = stream
                                else:
                                    stream.stop()
                            else:
                                stream.stop()
                        except Exception as e:
                            logger.debug(f"Index {i} unavailable: {e}")

                last_scan_time = current_time

            # --- Phase 2 & 3: Read & Analyze (Processing) ---
            # Create a list copy to safely modify dictionary during iteration
            for idx in list(active_streams.keys()):
                stream = active_streams[idx]

                # Get latest frame from thread buffer (non-blocking)
                ret, frame = stream.read()

                if not ret:
                    logger.warning(f"🔴 CAMERA DISCONNECTED: Index {idx}")
                    stream.stop()
                    del active_streams[idx]
                    continue

                # Run Analysis logic
                try:
                    qr_data, _ = vision.detect_qr(frame)
                    if qr_data:
                        logger.info(f"✨ QR FOUND [Camera {idx}]: '{qr_data}'")
                except Exception as e:
                    logger.error(f"Analysis error on Camera {idx}: {e}")

            # Sleep briefly to reduce CPU usage (loop doesn't need 1000Hz)
            time.sleep(0.05)

    except KeyboardInterrupt:
        logger.info("User requested exit.")
    finally:
        logger.info("Shutting down streams...")
        for idx, stream in active_streams.items():
            stream.stop()
        logger.info("Cleanup complete.")


if __name__ == "__main__":
    main()
