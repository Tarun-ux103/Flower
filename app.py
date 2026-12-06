from pathlib import Path

from flask import Flask, abort, render_template, send_file


PROJECT_ROOT = Path(__file__).resolve().parent
app = Flask(__name__)


@app.get("/")
def index():
    return render_template("index.html")


@app.get("/flower.png")
def flower_image():
    image_path = PROJECT_ROOT / "realistic_rose.png"
    if not image_path.is_file():
        abort(404, description="Render the rose scene to create realistic_rose.png.")
    return send_file(image_path, mimetype="image/png", conditional=True)


@app.get("/rose.blend")
def blender_scene():
    scene_path = PROJECT_ROOT / "Rose.blend"
    if not scene_path.is_file():
        abort(404, description="Rose.blend is not available.")
    return send_file(scene_path, as_attachment=True, download_name="Rose.blend")


@app.get("/rose.glb")
def glb_model():
    model_path = PROJECT_ROOT / "realistic_rose.glb"
    if not model_path.is_file():
        abort(404, description="Run realistic_rose.py to export the interactive 3D model.")
    return send_file(model_path, mimetype="model/gltf-binary", conditional=True)


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)