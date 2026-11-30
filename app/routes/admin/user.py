from flask import Blueprint, jsonify, request
from flask_wtf import FlaskForm
from wtforms import StringField
from wtforms.validators import DataRequired, Email, Length
from app.extensions import db
from app.models.User import User
from sqlalchemy import select, exists, or_
from app.decorators import admin_auth_required
from app.common import generate_error_response

userRoutes = Blueprint("user", __name__)

class RegisterForm(FlaskForm):
    name = StringField('Name', validators=[DataRequired(), Length(max=80, message="Name must be less than 80 characters")])
    username = StringField('Username', validators=[DataRequired(), Length(max=80, message="Username must be less than 80 characters")])
    email = StringField('Email', validators=[DataRequired(), Email("Must be a valid e-mail"), Length(max=120, message="Email must be less than 120 characters")])
    password = StringField('Password', validators=[DataRequired()])
    role = StringField('Role', validators=[])

class UpdateForm(FlaskForm):
    name = StringField('Name', validators=[DataRequired(), Length(max=80, message="Name must be less than 80 characters")])
    role = StringField('Role', validators=[])

# Route to get all users
@userRoutes.route("/", methods=["GET"])
@admin_auth_required
def get_users():
    stmt = select(User)
    users = db.session.scalars(stmt).all()
    return jsonify({"status": "success", "users": [u.get_profile() for u in users]})


@userRoutes.route('/<int:user_id>', methods=['GET'])
@admin_auth_required
def get_user(user_id):
    user = db.session.get(User, user_id)
    if not user:
        return generate_error_response("User not found", 404)
    return jsonify({"status": "success", "user": user.get_profile()})


@userRoutes.route('/<int:user_id>', methods=['PUT'])
@admin_auth_required
def update_user(user_id):
    user = db.session.get(User, user_id)
    if not user:
        return generate_error_response("User not found", 404)

    json_data = request.get_json(silent=True) or {}
    form = UpdateForm(data=json_data)

    if form.validate():
        user.name = form.name.data
        user.role = form.role.data
        db.session.commit()
        return jsonify({"status": "success", "message": "User updated successfully", "user": user.get_profile()}), 200
    else:
        return generate_error_response("Validation failed", 400, errors=form.errors)


@userRoutes.route('/<int:user_id>', methods=['DELETE'])
@admin_auth_required
def delete_user(user_id):
    user = db.session.get(User, user_id)
    if not user:
        return generate_error_response("User not found", 404)

    db.session.delete(user)
    db.session.commit()
    return jsonify({"status": "success", "message": "User deleted successfully"}), 200



@userRoutes.route('/', methods=['POST'])
@admin_auth_required
def register():
    json_data = request.get_json(silent=True) or {}
    form = RegisterForm(data=json_data)
    

    if form.validate():
        user_exists = db.session.scalar(select(
            exists().where(
                or_(
                    User.email == form.email.data,
                    User.username == form.username.data,
                )
            )
        ))

        if user_exists:
            return generate_error_response("Username or email already used", 400)
        
        user = User(name=form.name.data, username=form.username.data, email=form.email.data, role=form.role.data)
        user.set_password(form.password.data)

        if form.role.data == "admin":
            user.role = "admin"

        db.session.add(user)
        db.session.commit()
        
        return jsonify({"status": "success", "message": "User registered successfully", "user": user.get_profile()}), 200
    else:
        return generate_error_response("Validation failed", 400, errors=form.errors)

    
