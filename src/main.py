import os
import sys
# DON'T CHANGE THIS !!!
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from flask import Flask, send_from_directory
from flask_jwt_extended import JWTManager
from flask_cors import CORS
from src.models.user import db
from src.routes.user import user_bp
from src.routes.auth import auth_bp, check_if_token_revoked
from src.routes.users import users_bp
from src.routes.locations import locations_bp
from src.routes.time_tracking import time_bp
from src.routes.requests import requests_bp
from src.routes.notifications import notifications_bp
from src.routes.export import export_bp
from src.routes.schedules import schedules_bp
from src.routes.calendar import calendar_bp
from src.routes.audit import audit_bp

app = Flask(__name__, static_folder=os.path.join(os.path.dirname(__file__), 'static'))
app.config['SECRET_KEY'] = 'asdf#FGSgvasgf$5$WGT'
app.config['JWT_SECRET_KEY'] = 'jwt-secret-string-change-in-production'

# Enable CORS for all routes
CORS(app, origins="*")

# Initialize JWT
jwt = JWTManager(app)
jwt.token_in_blocklist_loader(check_if_token_revoked)

# Register blueprints
app.register_blueprint(user_bp, url_prefix='/api')
app.register_blueprint(auth_bp, url_prefix='/api/auth')
app.register_blueprint(users_bp, url_prefix='/api/users')
app.register_blueprint(locations_bp, url_prefix='/api/locations')
app.register_blueprint(time_bp, url_prefix='/api/time')
app.register_blueprint(requests_bp, url_prefix='/api/requests')
app.register_blueprint(notifications_bp, url_prefix='/api/notifications')
app.register_blueprint(export_bp, url_prefix='/api/export')
app.register_blueprint(schedules_bp, url_prefix='/api/schedules')
app.register_blueprint(calendar_bp, url_prefix='/api/calendar')
app.register_blueprint(audit_bp, url_prefix='/api/audit')

# Database configuration
app.config['SQLALCHEMY_DATABASE_URI'] = f"sqlite:///{os.path.join(os.path.dirname(__file__), 'database', 'app.db')}"
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
db.init_app(app)

# Create tables and default admin user
with app.app_context():
    db.create_all()
    
    # Create default admin user if it doesn't exist
    from src.models.user import User
    from src.models.schedule import WorkSchedule, ScheduleException
    admin_user = User.query.filter_by(username='admin').first()
    if not admin_user:
        admin_user = User(
            username='admin',
            email='admin@company.com',
            first_name='System',
            last_name='Administrator',
            role='management'
        )
        admin_user.set_password('admin123')
        db.session.add(admin_user)
        db.session.commit()
        print("Default admin user created: username=admin, password=admin123")

@app.route('/', defaults={'path': ''})
@app.route('/<path:path>')
def serve(path):
    static_folder_path = app.static_folder
    if static_folder_path is None:
            return "Static folder not configured", 404

    if path != "" and os.path.exists(os.path.join(static_folder_path, path)):
        return send_from_directory(static_folder_path, path)
    else:
        index_path = os.path.join(static_folder_path, 'index.html')
        if os.path.exists(index_path):
            return send_from_directory(static_folder_path, 'index.html')
        else:
            return "index.html not found", 404


if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
