from flask import Flask, render_template, request
import os
from exif_core import extract_exif

app = Flask(__name__)
app.config["UPLOAD_FOLDER"] = "uploads"

os.makedirs("uploads", exist_ok=True)

@app.route("/")
def upload_page():
    return render_template("upload.html")

@app.route("/extract", methods=["POST"])
def extract_page():
    if "image" not in request.files:
        return "No file uploaded."

    file = request.files["image"]

    if file.filename == "":
        return "No selected file."

    filepath = os.path.join(app.config["UPLOAD_FOLDER"], file.filename)
    file.save(filepath)

    metadata = extract_exif(filepath)

    return render_template("results.html", metadata=metadata, filename=file.filename)

if __name__ == "__main__":
    app.run(debug=True)