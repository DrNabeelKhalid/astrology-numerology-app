"""Launcher for Hugging Face Spaces (Gradio SDK): runs the FastAPI site on port 7860."""
import os
import sys

import uvicorn

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "backend"))

# ZeroGPU Spaces stop an app that has no @spaces.GPU function. This app needs no GPU,
# so register a do-nothing one when the `spaces` package exists (it does not locally).
try:
    import spaces

    @spaces.GPU
    def _gpu_placeholder():
        return None
except ImportError:
    pass

from main import app  # noqa: E402

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=int(os.environ.get("PORT", 7860)))
