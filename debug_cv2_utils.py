import cv2

print(f"OpenCV Version: {cv2.__version__}")

try:
    print(f"cv2.utils: {cv2.utils}")
    print(f"dir(cv2.utils): {dir(cv2.utils)}")
except AttributeError:
    print("cv2.utils does not exist")

try:
    import cv2.utils.logging

    print("Imported cv2.utils.logging successfully")
except ImportError:
    print("Could not import cv2.utils.logging")
except AttributeError:
    print("AttributeError importing cv2.utils.logging")
