"""Launcher for Hugging Face Spaces (Gradio SDK).

The real site is the FastAPI app in backend/main.py. Because a ZeroGPU Space insists on
finding a @spaces.GPU function registered through Gradio, a tiny hidden Gradio app carrying
one such function is mounted at /gradio. The site itself is served at "/" and uses no GPU.
"""
import os
import sys

import gradio as gr
import uvicorn
from fastapi import FastAPI

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "backend"))

try:
    import spaces

    gpu = spaces.GPU
except ImportError:  # running locally or on a CPU host
    def gpu(fn):
        return fn

from main import app as site  # noqa: E402


@gpu
def ping(text: str) -> str:
    return "ok"


with gr.Blocks(title="Astro Numerics") as demo:
    gr.Markdown("Service endpoint. The site is at the root address.")
    box = gr.Textbox(visible=False)
    out = gr.Textbox(visible=False)
    gr.Button("ping", visible=False).click(ping, box, out, api_name="ping")

root = FastAPI()
root = gr.mount_gradio_app(root, demo, path="/gradio")
root.mount("/", site)  # mounted last so the site handles every other address

if __name__ == "__main__":
    uvicorn.run(root, host="0.0.0.0", port=int(os.environ.get("PORT", 7860)))
