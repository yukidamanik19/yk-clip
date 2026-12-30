"""Run once after installing the Mac dependencies or moving to a new Mac."""
from pathlib import Path
import os

root = Path(__file__).resolve().parents[1]
os.environ["XDG_CACHE_HOME"] = str(root / ".cache")
os.environ["HF_HOME"] = str(root / ".cache" / "huggingface")

if __name__ == "__main__":
    from huggingface_hub import snapshot_download
    from demucs.pretrained import get_model
    get_model("htdemucs")
    snapshot_download("mlx-community/whisper-large-v3-turbo",
                      local_dir=root / ".cache" / "whisper-turbo",
                      allow_patterns=["config.json", "weights.safetensors"])
