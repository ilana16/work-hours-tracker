from flask_sqlalchemy import SQLAlchemy
from datetime import datetime
from werkzeug.security import generate_password_hash, check_password_hash

db = SQLAlchemy()

class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), nullable=False, default='employee')  # 'employee' or 'management'
    first_name = db.Column(db.String(50), nullable=False)
    last_name = db.Column(db.String(50), nullable=False)
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    assigned_location_id = db.Column(db.Integer, db.ForeignKey('location.id'), nullable=True)
    
    # Relationships
    time_entries = db.relationship('TimeEntry', backref='user', lazy=True)
    requests = db.relationship('Request', foreign_keys='Request.user_id', backref='user', lazy=True)
    notifications = db.relationship('Notification', backref='user', lazy=True)
    audit_logs = db.relationship('AuditLog', backref='user', lazy=True)
    assigned_location = db.relationship('Location', foreign_keys=[assigned_location_id], backref='assigned_users', lazy=True)

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    def __repr__(self):
        return f'<User {self.username}>'

    def to_dict(self):
        return {
            'id': self.id,
            'username': self.username,
            'email': self.email,
            'role': self.role,
            'first_name': self.first_name,
            'last_name': self.last_name,
            'is_active': self.is_active,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'assigned_location_id': self.assigned_location_id
        }

class Location(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    address = db.Column(db.String(255), nullable=False)
    latitude = db.Column(db.Float, nullable=False)
    longitude = db.Column(db.Float, nullable=False)
    radius_meters = db.Column(db.Integer, nullable=False, default=50)  # 20-500 meters
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    created_by = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)

    def __repr__(self):
        return f'<Location {self.name}>'

    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'address': self.address,
            'latitude': self.latitude,
            'longitude': self.longitude,
            'radius_meters': self.radius_meters,
            'is_active': self.is_active,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'created_by': self.created_by
        }

class TimeEntry(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    clock_in_time = db.Column(db.DateTime, nullable=False)
    clock_out_time = db.Column(db.DateTime, nullable=True)
    break_start_time = db.Column(db.DateTime, nullable=True)
    break_end_time = db.Column(db.DateTime, nullable=True)
    total_break_minutes = db.Column(db.Integer, default=0)
    clock_in_location_id = db.Column(db.Integer, db.ForeignKey('location.id'), nullable=True)
    clock_out_location_id = db.Column(db.Integer, db.ForeignKey('location.id'), nullable=True)
    clock_in_manual = db.Column(db.Boolean, default=False)  # True if GPS was unavailable
    clock_out_manual = db.Column(db.Boolean, default=False)
    project_task = db.Column(db.String(255), nullable=True)  # Optional categorization
    notes = db.Column(db.Text, nullable=True)
    status = db.Column(db.String(20), default='active')  # 'active', 'completed', 'edited'
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    clock_in_location = db.relationship('Location', foreign_keys=[clock_in_location_id], lazy=True)
    clock_out_location = db.relationship('Location', foreign_keys=[clock_out_location_id], lazy=True)

    def __repr__(self):
        return f'<TimeEntry {self.id} - User {self.user_id}>'

    def to_dict(self):
        return {
            'id': self.id,
            'user_id': self.user_id,
            'clock_in_time': self.clock_in_time.isoformat() if self.clock_in_time else None,
            'clock_out_time': self.clock_out_time.isoformat() if self.clock_out_time else None,
            'break_start_time': self.break_start_time.isoformat() if self.break_start_time else None,
            'break_end_time': self.break_end_time.isoformat() if self.break_end_time else None,
            'total_break_minutes': self.total_break_minutes,
            'clock_in_location_id': self.clock_in_location_id,
            'clock_out_location_id': self.clock_out_location_id,
            'clock_in_manual': self.clock_in_manual,
            'clock_out_manual': self.clock_out_manual,
            'project_task': self.project_task,
            'notes': self.notes,
            'status': self.status,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None
        }

class Request(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    request_type = db.Column(db.String(20), nullable=False)  # 'write_in', 'edit'
    time_entry_id = db.Column(db.Integer, db.ForeignKey('time_entry.id'), nullable=True)  # For edits
    requested_clock_in = db.Column(db.DateTime, nullable=True)
    requested_clock_out = db.Column(db.DateTime, nullable=True)
    requested_break_minutes = db.Column(db.Integer, nullable=True)
    project_task = db.Column(db.String(255), nullable=True)
    reason = db.Column(db.Text, nullable=False)
    status = db.Column(db.String(20), default='pending')  # 'pending', 'approved', 'denied'
    reviewed_by = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=True)
    reviewed_at = db.Column(db.DateTime, nullable=True)
    review_notes = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    # Relationships
    time_entry = db.relationship('TimeEntry', backref='requests', lazy=True)
    reviewer = db.relationship('User', foreign_keys=[reviewed_by], lazy=True)

    def __repr__(self):
        return f'<Request {self.id} - {self.request_type}>'

    def to_dict(self):
        return {
            'id': self.id,
            'user_id': self.user_id,
            'request_type': self.request_type,
            'time_entry_id': self.time_entry_id,
            'requested_clock_in': self.requested_clock_in.isoformat() if self.requested_clock_in else None,
            'requested_clock_out': self.requested_clock_out.isoformat() if self.requested_clock_out else None,
            'requested_break_minutes': self.requested_break_minutes,
            'project_task': self.project_task,
            'reason': self.reason,
            'status': self.status,
            'reviewed_by': self.reviewed_by,
            'reviewed_at': self.reviewed_at.isoformat() if self.reviewed_at else None,
            'review_notes': self.review_notes,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }

class Notification(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    title = db.Column(db.String(255), nullable=False)
    message = db.Column(db.Text, nullable=False)
    notification_type = db.Column(db.String(50), nullable=False)  # 'request_approved', 'request_denied', 'new_request', etc.
    is_read = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    related_request_id = db.Column(db.Integer, db.ForeignKey('request.id'), nullable=True)

    # Relationships
    related_request = db.relationship('Request', backref='notifications', lazy=True)

    def __repr__(self):
        return f'<Notification {self.id} - {self.title}>'

    def to_dict(self):
        return {
            'id': self.id,
            'user_id': self.user_id,
            'title': self.title,
            'message': self.message,
            'notification_type': self.notification_type,
            'is_read': self.is_read,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'related_request_id': self.related_request_id
        }

class AuditLog(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    action = db.Column(db.String(100), nullable=False)
    target_type = db.Column(db.String(50), nullable=False)  # 'user', 'time_entry', 'location', etc.
    target_id = db.Column(db.Integer, nullable=False)
    old_values = db.Column(db.Text, nullable=True)  # JSON string of old values
    new_values = db.Column(db.Text, nullable=True)  # JSON string of new values
    ip_address = db.Column(db.String(45), nullable=True)
    user_agent = db.Column(db.String(255), nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def __repr__(self):
        return f'<AuditLog {self.id} - {self.action}>'

    def to_dict(self):
        return {
            'id': self.id,
            'user_id': self.user_id,
            'action': self.action,
            'target_type': self.target_type,
            'target_id': self.target_id,
            'old_values': self.old_values,
            'new_values': self.new_values,
            'ip_address': self.ip_address,
            'user_agent': self.user_agent,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }

