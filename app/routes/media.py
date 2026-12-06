import os
from flask import Blueprint, send_file, current_app
from app.common import generate_error_response

mediaRoutes = Blueprint("media", __name__)

@mediaRoutes.route("/uploads/<filename>", methods=["GET"])
def get_uploaded_file(filename):
    upload_dir = current_app.config["UPLOAD_FOLDER"]
    file_path = os.path.join(upload_dir, filename)
    print(f"Looking for file at: {file_path}")
    if os.path.exists(file_path):
        return send_file(file_path)
    return generate_error_response("File not found", 404)