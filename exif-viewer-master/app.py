from flask import Flask, render_template, request, session, Response
import os
import json
from werkzeug.utils import secure_filename
from exif_core import extract_exif, get_key_metadata, metadata_to_text

app = Flask(__name__)
app.secret_key = "exif-viewer-secret-key"

app.config["UPLOAD_FOLDER"] = "uploads"
app.config["MAX_CONTENT_LENGTH"] = 5 * 1024 * 1024  # 5MB

ALLOWED_EXTENSIONS = {"jpg", "jpeg", "png"}

os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)


def allowed_file(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS


@app.route("/")
def upload_page():
    return render_template("upload.html")


@app.route("/extract", methods=["POST"])
def extract_page():
    if "image" not in request.files:
        return render_template("upload.html", error="No file was uploaded.")

    file = request.files["image"]

    if file.filename == "":
        return render_template("upload.html", error="No file was selected.")

    if not allowed_file(file.filename):
        return render_template("upload.html", error="Only JPG, JPEG, and PNG files are allowed.")

    safe_filename = secure_filename(file.filename)
    filepath = os.path.join(app.config["UPLOAD_FOLDER"], safe_filename)

    try:
        file.save(filepath)

        metadata = extract_exif(filepath)
        key_metadata = get_key_metadata(metadata)

        if os.path.exists(filepath):
            os.remove(filepath)

        if "error" not in metadata:
            session["metadata"] = metadata
            session["filename"] = safe_filename
        else:
            session.pop("metadata", None)
            session.pop("filename", None)

        return render_template(
            "results.html",
            metadata=metadata,
            key_metadata=key_metadata,
            filename=safe_filename
        )

    except Exception as e:
        if os.path.exists(filepath):
            os.remove(filepath)

        return render_template("upload.html", error=f"Something went wrong while processing the image: {str(e)}")


@app.route("/download/json")
def download_json():
    metadata = session.get("metadata")

    if not metadata:
        return render_template("upload.html", error="No metadata available to download.")

    json_data = json.dumps(metadata, indent=4)

    return Response(
        json_data,
        mimetype="application/json",
        headers={"Content-Disposition": "attachment; filename=exif_metadata.json"}
    )


@app.route("/download/text")
def download_text():
    metadata = session.get("metadata")

    if not metadata:
        return render_template("upload.html", error="No metadata available to download.")

    text_data = metadata_to_text(metadata)

    return Response(
        text_data,
        mimetype="text/plain",
        headers={"Content-Disposition": "attachment; filename=exif_metadata.txt"}
    )


@app.errorhandler(413)
def file_too_large(error):
    return render_template("upload.html", error="File is too large. Please upload an image under 5MB."), 413


if __name__ == "__main__":
    app.run(debug=True)