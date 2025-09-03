from flask_sqlalchemy import SQLAlchemy
from datetime import datetime, time
from src.models.user import db

class WorkSchedule(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    day_of_week = db.Column(db.Integer, nullable=False)  # 0=Monday, 6=Sunday
    start_time = db.Column(db.Time, nullable=False)
    end_time = db.Column(db.Time, nullable=False)
    break_duration_minutes = db.Column(db.Integer, default=30)
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    created_by = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)

    # Relationships
    user = db.relationship('User', foreign_keys=[user_id], backref='work_schedules', lazy=True)
    creator = db.relationship('User', foreign_keys=[created_by], lazy=True)

    def __repr__(self):
        return f'<WorkSchedule {self.id} - User {self.user_id} - Day {self.day_of_week}>'

    def to_dict(self):
        return {
            'id': self.id,
            'user_id': self.user_id,
            'day_of_week': self.day_of_week,
            'day_name': ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday'][self.day_of_week],
            'start_time': self.start_time.strftime('%H:%M:%S') if self.start_time else None,
            'end_time': self.end_time.strftime('%H:%M:%S') if self.end_time else None,
            'break_duration_minutes': self.break_duration_minutes,
            'is_active': self.is_active,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'created_by': self.created_by
        }

    def get_expected_hours(self):
        """Calculate expected work hours for this schedule"""
        if not self.start_time or not self.end_time:
            return 0
        
        # Calculate total time
        start_minutes = self.start_time.hour * 60 + self.start_time.minute
        end_minutes = self.end_time.hour * 60 + self.end_time.minute
        
        # Handle overnight shifts
        if end_minutes < start_minutes:
            end_minutes += 24 * 60
        
        total_minutes = end_minutes - start_minutes
        work_minutes = total_minutes - (self.break_duration_minutes or 0)
        
        return work_minutes / 60

class ScheduleException(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    date = db.Column(db.Date, nullable=False)
    exception_type = db.Column(db.String(20), nullable=False)  # 'holiday', 'vacation', 'sick', 'personal', 'modified_schedule'
    start_time = db.Column(db.Time, nullable=True)  # For modified schedules
    end_time = db.Column(db.Time, nullable=True)  # For modified schedules
    break_duration_minutes = db.Column(db.Integer, nullable=True)  # For modified schedules
    notes = db.Column(db.Text, nullable=True)
    is_paid = db.Column(db.Boolean, default=True)  # Whether the exception is paid time off
    approved_by = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    created_by = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)

    # Relationships
    user = db.relationship('User', foreign_keys=[user_id], backref='schedule_exceptions', lazy=True)
    approver = db.relationship('User', foreign_keys=[approved_by], lazy=True)
    creator = db.relationship('User', foreign_keys=[created_by], lazy=True)

    def __repr__(self):
        return f'<ScheduleException {self.id} - {self.exception_type} - {self.date}>'

    def to_dict(self):
        return {
            'id': self.id,
            'user_id': self.user_id,
            'date': self.date.isoformat() if self.date else None,
            'exception_type': self.exception_type,
            'start_time': self.start_time.strftime('%H:%M:%S') if self.start_time else None,
            'end_time': self.end_time.strftime('%H:%M:%S') if self.end_time else None,
            'break_duration_minutes': self.break_duration_minutes,
            'notes': self.notes,
            'is_paid': self.is_paid,
            'approved_by': self.approved_by,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'created_by': self.created_by
        }

    def get_expected_hours(self):
        """Calculate expected work hours for this exception (if it's a modified schedule)"""
        if self.exception_type != 'modified_schedule' or not self.start_time or not self.end_time:
            return 0
        
        # Calculate total time
        start_minutes = self.start_time.hour * 60 + self.start_time.minute
        end_minutes = self.end_time.hour * 60 + self.end_time.minute
        
        # Handle overnight shifts
        if end_minutes < start_minutes:
            end_minutes += 24 * 60
        
        total_minutes = end_minutes - start_minutes
        work_minutes = total_minutes - (self.break_duration_minutes or 0)
        
        return work_minutes / 60

