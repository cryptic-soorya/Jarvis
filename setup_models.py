import os
from huggingface_hub import snapshot_download

# Create a 'models' folder to keep things organized
os.makedirs("models", exist_ok=True)

print("--- DOWNLOADING JARVIS COMPONENTS ---")
print("This depends on your internet speed. Grab a coffee.")

# 1. THE EYES (Vision Model)
# We use the 4-bit quantized version of Qwen2.5-VL for MLX. 
# It's fast and light on memory.
print("\n[1/3] Downloading The Eyes (Qwen2.5-VL-7B-4bit)...")
snapshot_download(
    repo_id="mlx-community/Qwen2.5-VL-7B-Instruct-4bit",
    local_dir="models/eyes_qwen"
)

# 2. THE EARS (Whisper)
# We will use the 'distil-large-v3' optimized for MLX.
print("\n[2/3] Downloading The Ears (Whisper-Large-V3-MLX)...")
snapshot_download(
    repo_id="mlx-community/whisper-large-v3-mlx",
    local_dir="models/ears_whisper"
)

# 3. THE MOUTH (Kokoro)
# Downloading the Kokoro weights (v0.19 is the standard reliable one)
print("\n[3/3] Downloading The Mouth (Kokoro-82M)...")
snapshot_download(
    repo_id="hexgrad/Kokoro-82M",
    local_dir="models/mouth_kokoro"
)

print("\n--- DOWNLOAD COMPLETE ---")
print("You are ready to build main.py")