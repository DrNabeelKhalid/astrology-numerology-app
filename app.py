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
    # The Space's App tab renders this page, so show the real site inside it.
    gr.HTML('<iframe src="/" style="width:100%;height:92vh;border:0"></iframe>')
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
    # Routes match in order. Gradio keeps its own addresses (/config, /gradio_api, assets...)
    # so the Space's App tab can load; the site takes everything else, including "/".
    routes = demo.app.router.routes
    root_routes = [r for r in routes if getattr(r, "path", None) == "/"]
    others = [r for r in routes if r not in root_routes]
    routes[:] = others + [Mount("/", app=site)] + root_routes
    demo.block_thread()


if __name__ == "__main__":
    serve()
