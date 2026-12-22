# The voice detector (T1.27) is a DLL and a model file inside the package; PyInstaller has no
# stock hook for it. CI's self-test of the built exe fails if either is missing.
from PyInstaller.utils.hooks import collect_data_files, collect_dynamic_libs

datas = collect_data_files("silero_vad_lite", includes=["data/*.onnx", "data/LICENSE*"])
binaries = collect_dynamic_libs("silero_vad_lite")
