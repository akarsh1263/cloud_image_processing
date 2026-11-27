from flask import Flask, render_template, request, send_file
from PIL import Image, ImageFilter, ImageEnhance
import io
import os
import time
from PIL import Image, ImageFilter, ImageEnhance

app = Flask(__name__)

# Maximum upload size: 10 MB
app.config["MAX_CONTENT_LENGTH"] = 10 * 1024 * 1024

ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "webp"}


def allowed_file(filename):
    return (
        "." in filename
        and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS
    )


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/health")
def health():
    return {"status": "healthy"}, 200


@app.route("/benchmark", methods=["GET"])
def benchmark():

    # Get workload intensity from query parameter
    try:
        intensity = int(request.args.get("intensity", 1))
    except ValueError:
        return {"error": "Intensity must be an integer"}, 400

    if intensity not in [1, 2, 3]:
        return {"error": "Intensity must be 1, 2, or 3"}, 400

    # Start measuring processing time
    start_time = time.perf_counter()

    # Generate an image internally
    dimensions = {
        1: (500, 500),
        2: (1000, 1000),
        3: (1500, 1500)
    }

    width, height = dimensions[intensity]

    image = Image.effect_noise((width, height), 100).convert("RGB")

    # Perform computational operations
    for _ in range(intensity):

        image = image.filter(
            ImageFilter.GaussianBlur(radius=2)
        )

        image = image.filter(
            ImageFilter.SHARPEN
        )

        image = ImageEnhance.Contrast(image).enhance(1.2)

    # Encode image to simulate actual processing
    output = io.BytesIO()

    image.save(
        output,
        format="JPEG",
        quality=85
    )

    processing_time = time.perf_counter() - start_time

    return {
        "status": "success",
        "intensity": intensity,
        "image_dimensions": f"{width}x{height}",
        "processing_time_ms": round(processing_time * 1000, 2),
        "output_size_bytes": output.tell()
    }, 200


@app.route("/process", methods=["POST"])
def process_image():

    if "image" not in request.files:
        return "No image uploaded.", 400

    file = request.files["image"]

    if file.filename == "":
        return "No image selected.", 400

    if not allowed_file(file.filename):
        return "Unsupported image format.", 400

    try:
        # Open uploaded image
        image = Image.open(file).convert("RGB")

        # -----------------------------
        # Read processing parameters
        # -----------------------------

        grayscale = request.form.get("grayscale") == "on"
        blur = request.form.get("blur") == "on"
        sharpen = request.form.get("sharpen") == "on"

        resize_width = request.form.get("resize_width", "800")

        try:
            resize_width = int(resize_width)
        except ValueError:
            resize_width = 800

        # Prevent unreasonable dimensions
        resize_width = max(100, min(resize_width, 3000))

        # Processing intensity: 1, 2, or 3
        try:
            intensity = int(request.form.get("intensity", "1"))
        except ValueError:
            intensity = 1

        intensity = max(1, min(intensity, 3))

        # -----------------------------
        # Resize
        # -----------------------------

        if resize_width > 0:
            ratio = resize_width / image.width
            new_height = int(image.height * ratio)

            image = image.resize(
                (resize_width, new_height),
                Image.Resampling.LANCZOS
            )

        # -----------------------------
        # Grayscale
        # -----------------------------

        if grayscale:
            image = image.convert("L").convert("RGB")

        # -----------------------------
        # Blur
        # -----------------------------

        if blur:

            blur_radius = {
                1: 1,
                2: 3,
                3: 6
            }[intensity]

            image = image.filter(
                ImageFilter.GaussianBlur(radius=blur_radius)
            )

        # -----------------------------
        # Sharpen
        # -----------------------------

        if sharpen:

            for _ in range(intensity):
                image = image.filter(ImageFilter.SHARPEN)

        # -----------------------------
        # Additional processing
        # -----------------------------

        if intensity >= 2:

            # Slight contrast enhancement
            contrast = ImageEnhance.Contrast(image)

            image = contrast.enhance(
                1.0 + (0.15 * intensity)
            )

        # -----------------------------
        # Encode processed image
        # -----------------------------

        output = io.BytesIO()

        image.save(
            output,
            format="JPEG",
            quality=85
        )

        output.seek(0)

        return send_file(
            output,
            mimetype="image/jpeg",
            as_attachment=True,
            download_name="processed_image.jpg"
        )

    except Exception as e:
        return f"Image processing failed: {str(e)}", 500


@app.errorhandler(413)
def file_too_large(error):
    return "File is too large. Maximum allowed size is 10 MB.", 413


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))

    app.run(
        host="0.0.0.0",
        port=port
    )