import os
import uuid
from werkzeug.utils import secure_filename
from flask import Blueprint, jsonify, request
from flask_wtf import FlaskForm
from wtforms import StringField, IntegerField
from flask import Blueprint, current_app, jsonify, request
from wtforms.validators import DataRequired, Length, Email
from app.extensions import db
from app.models.Project import Project
from app.models.Media import Media
from sqlalchemy import select
from app.decorators import admin_auth_required
from app.common import generate_error_response
from PIL import Image, ImageOps
from app.images import delete_resized_variants

adminProjectRoutes = Blueprint("admin_project", __name__)

class ProjectForm(FlaskForm):
    name = StringField('Name', validators=[DataRequired(), Length(max=80, message="Name must be less than 80 characters")])
    description = StringField('Description', validators=[DataRequired()])
    short_description = StringField('Short Description', validators=[DataRequired()])
    url = StringField('URL', validators=[DataRequired(), Length(max=1024, message="URL must be less than 1024 characters")])
    category_id = StringField('Category ID', validators=[DataRequired()])
    year = IntegerField('Year', validators=[DataRequired()])

@adminProjectRoutes.route("/<int:project_id>", methods=["GET"]) 
@adminProjectRoutes.route("/", methods=["GET"])
@admin_auth_required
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
        return generate_error_response("Project not found", 404)


@adminProjectRoutes.route("/", methods=["POST"])
@admin_auth_required
def create_project():
    form = ProjectForm()
    if form.validate_on_submit():
        project = Project(
            name=form.name.data,
            description=form.description.data,
            short_description=form.short_description.data,
            url=form.url.data,
            category_id=form.category_id.data,
            year=form.year.data
        )
        db.session.add(project)
        db.session.commit()
        return jsonify({"status": "success", "project": project.get_summary()}), 201
    return generate_error_response("Validation failed", 400, errors=form.errors)


@adminProjectRoutes.route("/<int:project_id>", methods=["DELETE"])
@admin_auth_required
def delete_project(project_id):
    stmt = select(Project).where(Project.id == project_id)
    project = db.session.execute(stmt).scalar_one_or_none()
    if project:
        # delete the media files associated with the project from the filesystem
        for media in project.media:
            file_path = os.path.join(current_app.config["UPLOAD_FOLDER"] + "/projects", media.url)
            if os.path.exists(file_path):
                os.remove(file_path)
            delete_resized_variants(file_path)

        db.session.delete(project)
        db.session.commit()
        return jsonify({"status": "success"}), 200
    else:
        return generate_error_response("Project not found", 404)


@adminProjectRoutes.route("/<int:project_id>", methods=["PUT"])
@admin_auth_required
def update_project(project_id):
    form = ProjectForm()
    if form.validate_on_submit():
        stmt = select(Project).where(Project.id == project_id)
        project = db.session.execute(stmt).scalar_one_or_none()
        if project:
            project.name = form.name.data
            project.description = form.description.data
            project.short_description = form.short_description.data
            project.url = form.url.data
            project.category_id = form.category_id.data
            project.year = form.year.data
            db.session.commit()
            return jsonify({"status": "success", "project": project.get_summary()}), 200
        else:
            return generate_error_response("Project not found", 404)

    return generate_error_response("Validation failed", 400, errors=form.errors)


@adminProjectRoutes.route("/<int:project_id>/thumbnail/<int:media_id>", methods=["POST"])
@admin_auth_required
def set_project_thumbnail(project_id, media_id):
    stmt = select(Project).where(Project.id == project_id)
    project = db.session.execute(stmt).scalar_one_or_none()

    if not project:
        return generate_error_response("Project not found", 404)

    stmt = select(Media).where(Media.id == media_id, Media.project_id == project_id)

    if project.thumbnail_media:
        current_thumbnail_stmt = select(Media).where(Media.project_id == project.id, Media.id == project.thumbnail_media.id)
        current_thumbnail = db.session.execute(current_thumbnail_stmt).scalar_one_or_none()
        if current_thumbnail:
            current_thumbnail.is_thumbnail = False
            db.session.commit()
    media = db.session.execute(stmt).scalar_one_or_none()

    if not media:
        return generate_error_response("Media not found", 404)

    media.is_thumbnail = True
    db.session.commit()

    return jsonify({"status": "success", "project": project.get_summary()}), 200



@adminProjectRoutes.route("/<int:project_id>/media", methods=["POST"])
@admin_auth_required
def upload_project_media(project_id):
    stmt = select(Project).where(Project.id == project_id)
    project = db.session.execute(stmt).scalar_one_or_none()

    if not project:
        return generate_error_response("Project not found", 404)

    if "filepond" not in request.files:
        return generate_error_response("No media files provided", 400)

    media = request.files["filepond"]
    upload_dir = current_app.config["UPLOAD_FOLDER"] + "/projects"
    os.makedirs(upload_dir, exist_ok=True)

    # Validate that the uploaded file is an image
    try:
        with Image.open(media) as img:
            img.verify()
        
        media.seek(0)

        with Image.open(media) as img:
            filename = f"{uuid.uuid4().hex}.webp"
            file_path = os.path.join(upload_dir, filename)
            img = img.convert("RGBA")
            img = ImageOps.exif_transpose(img)
            img.save(file_path, "WEBP", quality=80, optimize=True, method=6)
    except (IOError, SyntaxError) as e:
        return generate_error_response("Invalid image file", 400)

    media_record = Media(
        project_id=project.id,
        url=filename,
        alt_text="Project Screenshot"
    )
    db.session.add(media_record)
    db.session.commit()

    return jsonify({"status": "success", "media": media_record.get_summary()}), 201


@adminProjectRoutes.route("/<int:project_id>/media/<int:media_id>", methods=["DELETE"])
@admin_auth_required
def delete_project_media(project_id, media_id):
    stmt = select(Project).where(Project.id == project_id)
    project = db.session.execute(stmt).scalar_one_or_none()

    if not project:
        return generate_error_response("Project not found", 404)

    stmt = select(Media).where(Media.id == media_id, Media.project_id == project_id)
    media = db.session.execute(stmt).scalar_one_or_none()

    if not media:
        return generate_error_response("Media not found", 404)


    # delete the media file from the filesystem
    file_path = os.path.join(current_app.config["UPLOAD_FOLDER"] + "/projects", media.url)
    if os.path.exists(file_path):
        os.remove(file_path)
    delete_resized_variants(file_path)

    db.session.delete(media)
    db.session.commit()

    return jsonify({"status": "success", "project": project.get_summary()}), 200
    