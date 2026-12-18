"""Launcher for Hugging Face Spaces (Gradio SDK).

The real site is the FastAPI app in backend/main.py. Because a ZeroGPU Space insists on
finding a @spaces.GPU function registered through Gradio, a tiny hidden Gradio app carrying
one such function is mounted at /gradio. The site itself is served at "/" and uses no GPU.
"""
import os
import sys

import gradio as gr
from starlette.routing import Mount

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

def serve():
    """Let Gradio own the port (Spaces expects that), then put the site in front of it."""
    if not getattr(demo, "is_running", False):
        demo.launch(
            server_name="0.0.0.0",
            server_port=int(os.environ.get("PORT", 7860)),
            prevent_thread_lock=True,
            show_error=True,
        )
    # Routes are matched in order, so the site's catch-all mount goes first.
    demo.app.router.routes.insert(0, Mount("/", app=site))
    demo.block_thread()


if __name__ == "__main__":
    serve()
