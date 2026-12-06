import os

from flask import Blueprint, current_app, jsonify, request, send_file
from app.extensions import db
from app.images import DEFAULT_THUMBNAIL_WIDTH, THUMBNAIL_WIDTHS, get_resized_variant
from app.models.Project import Project
from sqlalchemy import select

projectRoutes = Blueprint("project", __name__)

# The thumbnail URL is stable per project but the chosen image can change, so
# cache it briefly and let ETag revalidation handle the rest.
THUMBNAIL_MAX_AGE = 60 * 60
# Media files are stored under random UUID names and never rewritten, so they
# can be cached for a year.
MEDIA_MAX_AGE = 60 * 60 * 24 * 365

@projectRoutes.route("/<int:project_id>", methods=["GET"]) 
@projectRoutes.route("/", methods=["GET"]) 
def get_project(project_id=None):
    if project_id is None:
        stmt = select(Project)
        projects = db.session.execute(stmt).scalars().all()
        return jsonify([project.get_summary() for project in projects]), 200

    # Fetch the project from the database using the project_id
    stmt = select(Project).where(Project.id == project_id)
    project = db.session.execute(stmt).scalar_one_or_none()

    if project:
        # Return the project data as JSON
        return jsonify(project.get_info()), 200
    else:
        # Return an error message if the project is not found
        return jsonify({"error": "Project not found"}), 404


@projectRoutes.route("/<int:project_id>/thumbnail", methods=["GET"])
def get_project_thumbnail(project_id):
    stmt = select(Project).where(Project.id == project_id)
    project = db.session.execute(stmt).scalar_one_or_none()

    if project and project.thumbnail_media:
        upload_dir = current_app.config["UPLOAD_FOLDER"] + "/projects"
        filename = project.thumbnail_media.url  # Assuming the URL is the filename
        file_path = os.path.join(upload_dir, filename)
        if not os.path.exists(file_path):
            return jsonify({"error": "File not found"}), 404

        width = request.args.get("w", DEFAULT_THUMBNAIL_WIDTH, type=int)
        if width not in THUMBNAIL_WIDTHS:
            return jsonify({"error": "Unsupported width", "allowed": list(THUMBNAIL_WIDTHS)}), 400

        try:
            variant_path = get_resized_variant(file_path, width)
        except OSError:
            current_app.logger.exception("Could not resize thumbnail %s", file_path)
            variant_path = file_path

        return send_file(variant_path, max_age=THUMBNAIL_MAX_AGE)
    elif project:
        return jsonify({"error": "Thumbnail not found"}), 404
    else:
        return jsonify({"error": "Project not found"}), 404


@projectRoutes.route("/media/<string:filename>", methods=["GET"])
def get_media(filename):
    upload_dir = current_app.config["UPLOAD_FOLDER"] + "/projects"
    file_path = os.path.join(upload_dir, filename)
    if os.path.exists(file_path):
        response = send_file(file_path, max_age=MEDIA_MAX_AGE)
        response.cache_control.immutable = True
        return response
    return jsonify({"error": "File not found"}), 404
