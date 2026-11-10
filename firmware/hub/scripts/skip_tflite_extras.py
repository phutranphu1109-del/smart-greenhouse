# F03 / T04 – build helper for TensorFlowLite_ESP32@1.0.0
# The library also ships LCD/camera drivers (src/screen, src/bus) for its demos.
# They use old ESP-IDF 4 APIs and don't compile on Arduino core 3.x. We only need
# the TFLite interpreter, so we skip those folders instead of patching the library.
Import("env")

# Matched against the build path, e.g. .pio/build/yolo_uno/libXXX/TensorFlowLite_ESP32/screen/...
SKIP = ("TensorFlowLite_ESP32/screen/", "TensorFlowLite_ESP32/bus/",
        "TensorFlowLite_ESP32/src/screen/", "TensorFlowLite_ESP32/src/bus/")


def skip_extras(node):
    path = node.get_path().replace("\\", "/")
    if any(s in path for s in SKIP):
        return None  # None = don't compile this file
    return node


env.AddBuildMiddleware(skip_extras)
