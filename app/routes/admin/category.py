from flask import Blueprint, jsonify, request
from app.extensions import db
from app.models.Category import Category
from app.models.Project import Project
from sqlalchemy import select
from flask_wtf import FlaskForm
from wtforms import StringField
from wtforms.validators import DataRequired

adminCategoryRoutes = Blueprint("admin_category", __name__)

class CategoryForm(FlaskForm):
    name = StringField("Name", validators=[DataRequired()])


@adminCategoryRoutes.route("/<int:category_id>", methods=["GET"]) 
@adminCategoryRoutes.route("/", methods=["GET"]) 
def get_admin_category(category_id=None):
    if category_id is None:
        stmt = select(Category)
        categories = db.session.execute(stmt).scalars().all()
        return jsonify([category.get_summary() for category in categories]), 200

    stmt = select(Category).where(Category.id == category_id)
    category = db.session.execute(stmt).scalar_one_or_none()

    if category:
        return jsonify(category.get_info()), 200
    else:
        return jsonify({"error": "Category not found"}), 404


@adminCategoryRoutes.route("/", methods=["POST"])
def create_admin_category():
    form = CategoryForm()
    if form.validate_on_submit():
        new_category = Category(name=form.name.data)
        db.session.add(new_category)
        db.session.commit()
        return jsonify(new_category.get_info()), 201
    else:
        return jsonify({"error": "Invalid data"}), 400


@adminCategoryRoutes.route("/<int:category_id>", methods=["PUT"])
def update_admin_category(category_id):
    form = CategoryForm()
    if form.validate_on_submit():
        stmt = select(Category).where(Category.id == category_id)
        category = db.session.execute(stmt).scalar_one_or_none()
        if category:
            category.name = form.name.data
            db.session.commit()
            return jsonify(category.get_info()), 200
        else:
            return jsonify({"error": "Category not found"}), 404
    else:
        return jsonify({"error": "Invalid data"}), 400


@adminCategoryRoutes.route("/<int:category_id>", methods=["DELETE"])
def delete_admin_category(category_id):
    stmt = select(Category).where(Category.id == category_id)
    category = db.session.execute(stmt).scalar_one_or_none()
    if category:
        db.session.delete(category)
        db.session.commit()
        return jsonify({"message": "Category deleted"}), 200
    else:
        return jsonify({"error": "Category not found"}), 404
