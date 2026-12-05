# Cat2Link Backend

This is the backend service for the my personal portfolio application, responsible for managing projects, media, and categories. It provides RESTful APIs for admin operations and handles file uploads for media associated with projects.

## Features

- Manage projects, media, and categories
- RESTful APIs for admin operations
- File uploads for media associated with projects
- Data validation and error handling
- Relationship management between projects, media, and categories


## Installation

- Clone the repository: `git clone https://github.com/yourusername/cat2link-backend.git`
- Navigate to the project directory: `cd cat2link-backend`
- Install dependencies: `pip install -r requirements.txt`
- Set up the database: `flask --app "app:create_app(False)" db upgrade`
- Run the development server: `flask run`

## Deploying with Coolify

Select **Dockerfile** as the build pack and expose port `8000`. Configure these
environment variables in Coolify:

- `SECRET_KEY`: a long, randomly generated secret.
- `JWT_ACCESS_TIMEOUT`: access token lifetime in hours, for example `24`.
- `JWT_REFRESH_TIMEOUT`: refresh token lifetime in days, for example `14`.
- `CORS_ORIGIN`: the frontend's origin, for example `https://example.com`.
- `UPLOAD_FOLDER` (optional): defaults to `uploads`.

Add persistent storage mounts at `/app/instance` for the SQLite database and
`/app/uploads` for uploaded files. If `UPLOAD_FOLDER` is changed, mount that
location instead. The container runs database migrations before starting the
server. Use a single application instance because SQLite and uploaded files
are stored locally.