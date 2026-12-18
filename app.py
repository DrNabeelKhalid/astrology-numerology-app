"""Launcher for Hugging Face Spaces (Gradio SDK).

The real site is the FastAPI app in backend/main.py. A ZeroGPU Space insists on finding a
@spaces.GPU function registered through Gradio, so a tiny hidden Gradio app carrying one is
created. Gradio keeps its own addresses (/config, /gradio_api, assets...) so the Space's App
tab works; the site answers everything else, including "/".
"""
import os
import sys

os.environ["GRADIO_SSR_MODE"] = "False"  # must be set before gradio is imported

import gradio as gr
from gradio.routes import App as GradioApp
from starlette.routing import Mount

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "backend"))

from main import app as site  # noqa: E402


# Reorder routes whenever Gradio builds its web app, so it works no matter who launches it
# (this script, or the Spaces runner).
_create_app = GradioApp.create_app


def _create_app_with_site(*args, **kwargs):
    gradio_app = _create_app(*args, **kwargs)
    routes = gradio_app.router.routes
    if not any(isinstance(r, Mount) and r.app is site for r in routes):
        root_routes = [r for r in routes if getattr(r, "path", None) == "/"]
        others = [r for r in routes if r not in root_routes]
        routes[:] = others + [Mount("/", app=site)] + root_routes
    return gradio_app


GradioApp.create_app = staticmethod(_create_app_with_site)

try:
    import spaces

    gpu = spaces.GPU
except ImportError:  # running locally or on a CPU host
    def gpu(fn):
        return fn


@gpu
def ping(text: str) -> str:
    return "ok"


with gr.Blocks(title="Astro Numerics") as demo:
    # The Space's App tab renders this page, so show the real site inside it.
    gr.HTML('<iframe src="/" style="width:100%;height:92vh;border:0"></iframe>')
    box = gr.Textbox(visible=False)
    out = gr.Textbox(visible=False)
    gr.Button("ping", visible=False).click(ping, box, out, api_name="ping")


if __name__ == "__main__":
    if not getattr(demo, "is_running", False):
        demo.launch(
            server_name="0.0.0.0",
            server_port=int(os.environ.get("PORT", 7860)),
            prevent_thread_lock=True,
            show_error=True,
            # Spaces turn on Gradio's Node front end, which answers "/" itself and would
            # bypass the site; plain Python serving keeps the site on every address.
            ssr_mode=False,
        )
    demo.block_thread()
