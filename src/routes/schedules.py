from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity, get_jwt
from src.models.user import db, User, AuditLog
from src.models.schedule import WorkSchedule, ScheduleException
from datetime import datetime, time, date
import json

schedules_bp = Blueprint('schedules', __name__)

def require_management():
    """Decorator to require management role"""
    def decorator(f):
        def wrapper(*args, **kwargs):
            claims = get_jwt()
            if claims.get('role') != 'management':
                return jsonify({'error': 'Management access required'}), 403
            return f(*args, **kwargs)
        wrapper.__name__ = f.__name__
        return wrapper
    return decorator

@schedules_bp.route('', methods=['GET'])
@jwt_required()
def get_work_schedules():
    try:
        user_id = get_jwt_identity()
        claims = get_jwt()
        
        # Get query parameters
        target_user_id = request.args.get('user_id')
        
        # Build query
        query = WorkSchedule.query.filter_by(is_active=True)
        
        # Handle user filtering based on role
        if target_user_id:
            if claims.get('role') == 'management':
                query = query.filter_by(user_id=target_user_id)
            elif int(target_user_id) == user_id:
                query = query.filter_by(user_id=user_id)
            else:
                return jsonify({'error': 'Access denied'}), 403
        else:
            # Default behavior
            if claims.get('role') != 'management':
                query = query.filter_by(user_id=user_id)
        
        # Order by user and day of week
        schedules = query.order_by(WorkSchedule.user_id, WorkSchedule.day_of_week).all()
        
        # Group by user if management is viewing all schedules
        if claims.get('role') == 'management' and not target_user_id:
            schedules_by_user = {}
            for schedule in schedules:
                user = User.query.get(schedule.user_id)
                user_key = f"{user.first_name} {user.last_name}" if user else f"User {schedule.user_id}"
                
                if user_key not in schedules_by_user:
                    schedules_by_user[user_key] = {
                        'user_id': schedule.user_id,
                        'user_name': user_key,
                        'schedules': []
                    }
                
                schedules_by_user[user_key]['schedules'].append(schedule.to_dict())
            
            return jsonify({
                'schedules_by_user': list(schedules_by_user.values())
            }), 200
        else:
            return jsonify({
                'schedules': [schedule.to_dict() for schedule in schedules]
            }), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@schedules_bp.route('', methods=['POST'])
@jwt_required()
@require_management()
def create_work_schedule():
    try:
        current_user_id = get_jwt_identity()
        data = request.get_json()
        
        required_fields = ['user_id', 'day_of_week', 'start_time', 'end_time']
        for field in required_fields:
            if field not in data:
                return jsonify({'error': f'{field} is required'}), 400
        
        # Validate user exists
        user = User.query.get(data['user_id'])
        if not user:
            return jsonify({'error': 'User not found'}), 404
        
        # Validate day of week
        if not (0 <= data['day_of_week'] <= 6):
            return jsonify({'error': 'day_of_week must be between 0 (Monday) and 6 (Sunday)'}), 400
        
        # Parse times
        try:
            start_time = datetime.strptime(data['start_time'], '%H:%M:%S').time()
            end_time = datetime.strptime(data['end_time'], '%H:%M:%S').time()
        except ValueError:
            return jsonify({'error': 'Invalid time format. Use HH:MM:SS'}), 400
        
        # Check if schedule already exists for this user and day
        existing_schedule = WorkSchedule.query.filter_by(
            user_id=data['user_id'],
            day_of_week=data['day_of_week'],
            is_active=True
        ).first()
        
        if existing_schedule:
            return jsonify({'error': 'Schedule already exists for this user and day'}), 400
        
        # Create new schedule
        schedule = WorkSchedule(
            user_id=data['user_id'],
            day_of_week=data['day_of_week'],
            start_time=start_time,
            end_time=end_time,
            break_duration_minutes=data.get('break_duration_minutes', 30),
            created_by=current_user_id
        )
        
        db.session.add(schedule)
        db.session.commit()
        
        # Log the creation
        audit_log = AuditLog(
            user_id=current_user_id,
            action='create_work_schedule',
            target_type='work_schedule',
            target_id=schedule.id,
            new_values=json.dumps(schedule.to_dict()),
            ip_address=request.remote_addr,
            user_agent=request.headers.get('User-Agent')
        )
        db.session.add(audit_log)
        db.session.commit()
        
        return jsonify({
            'message': 'Work schedule created successfully',
            'schedule': schedule.to_dict()
        }), 201
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@schedules_bp.route('/<int:schedule_id>', methods=['PUT'])
@jwt_required()
@require_management()
def update_work_schedule(schedule_id):
    try:
        current_user_id = get_jwt_identity()
        schedule = WorkSchedule.query.get(schedule_id)
        
        if not schedule:
            return jsonify({'error': 'Schedule not found'}), 404
        
        data = request.get_json()
        old_values = schedule.to_dict()
        
        # Update allowed fields
        if 'start_time' in data:
            try:
                schedule.start_time = datetime.strptime(data['start_time'], '%H:%M:%S').time()
            except ValueError:
                return jsonify({'error': 'Invalid start_time format. Use HH:MM:SS'}), 400
        
        if 'end_time' in data:
            try:
                schedule.end_time = datetime.strptime(data['end_time'], '%H:%M:%S').time()
            except ValueError:
                return jsonify({'error': 'Invalid end_time format. Use HH:MM:SS'}), 400
        
        if 'break_duration_minutes' in data:
            schedule.break_duration_minutes = data['break_duration_minutes']
        
        if 'is_active' in data:
            schedule.is_active = data['is_active']
        
        db.session.commit()
        
        # Log the update
        audit_log = AuditLog(
            user_id=current_user_id,
            action='update_work_schedule',
            target_type='work_schedule',
            target_id=schedule_id,
            old_values=json.dumps(old_values),
            new_values=json.dumps(schedule.to_dict()),
            ip_address=request.remote_addr,
            user_agent=request.headers.get('User-Agent')
        )
        db.session.add(audit_log)
        db.session.commit()
        
        return jsonify({
            'message': 'Work schedule updated successfully',
            'schedule': schedule.to_dict()
        }), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@schedules_bp.route('/<int:schedule_id>', methods=['DELETE'])
@jwt_required()
@require_management()
def delete_work_schedule(schedule_id):
    try:
        current_user_id = get_jwt_identity()
        schedule = WorkSchedule.query.get(schedule_id)
        
        if not schedule:
            return jsonify({'error': 'Schedule not found'}), 404
        
        old_values = schedule.to_dict()
        
        # Soft delete by deactivating
        schedule.is_active = False
        db.session.commit()
        
        # Log the deletion
        audit_log = AuditLog(
            user_id=current_user_id,
            action='delete_work_schedule',
            target_type='work_schedule',
            target_id=schedule_id,
            old_values=json.dumps(old_values),
            ip_address=request.remote_addr,
            user_agent=request.headers.get('User-Agent')
        )
        db.session.add(audit_log)
        db.session.commit()
        
        return jsonify({'message': 'Work schedule deleted successfully'}), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@schedules_bp.route('/exceptions', methods=['GET'])
@jwt_required()
def get_schedule_exceptions():
    try:
        user_id = get_jwt_identity()
        claims = get_jwt()
        
        # Get query parameters
        target_user_id = request.args.get('user_id')
        start_date = request.args.get('start_date')
        end_date = request.args.get('end_date')
        
        # Build query
        query = ScheduleException.query
        
        # Handle user filtering based on role
        if target_user_id:
            if claims.get('role') == 'management':
                query = query.filter_by(user_id=target_user_id)
            elif int(target_user_id) == user_id:
                query = query.filter_by(user_id=user_id)
            else:
                return jsonify({'error': 'Access denied'}), 403
        else:
            # Default behavior
            if claims.get('role') != 'management':
                query = query.filter_by(user_id=user_id)
        
        # Date filtering
        if start_date:
            try:
                start_dt = datetime.strptime(start_date, '%Y-%m-%d').date()
                query = query.filter(ScheduleException.date >= start_dt)
            except ValueError:
                return jsonify({'error': 'Invalid start_date format. Use YYYY-MM-DD'}), 400
        
        if end_date:
            try:
                end_dt = datetime.strptime(end_date, '%Y-%m-%d').date()
                query = query.filter(ScheduleException.date <= end_dt)
            except ValueError:
                return jsonify({'error': 'Invalid end_date format. Use YYYY-MM-DD'}), 400
        
        # Order by date
        exceptions = query.order_by(ScheduleException.date.desc()).all()
        
        # Include user information for management
        exceptions_data = []
        for exception in exceptions:
            exception_dict = exception.to_dict()
            if claims.get('role') == 'management':
                user = User.query.get(exception.user_id)
                exception_dict['user'] = {
                    'id': user.id,
                    'username': user.username,
                    'first_name': user.first_name,
                    'last_name': user.last_name
                } if user else None
            exceptions_data.append(exception_dict)
        
        return jsonify({
            'exceptions': exceptions_data
        }), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@schedules_bp.route('/exceptions', methods=['POST'])
@jwt_required()
@require_management()
def create_schedule_exception():
    try:
        current_user_id = get_jwt_identity()
        data = request.get_json()
        
        required_fields = ['user_id', 'date', 'exception_type']
        for field in required_fields:
            if field not in data:
                return jsonify({'error': f'{field} is required'}), 400
        
        # Validate user exists
        user = User.query.get(data['user_id'])
        if not user:
            return jsonify({'error': 'User not found'}), 404
        
        # Validate exception type
        valid_types = ['holiday', 'vacation', 'sick', 'personal', 'modified_schedule']
        if data['exception_type'] not in valid_types:
            return jsonify({'error': f'exception_type must be one of: {", ".join(valid_types)}'}), 400
        
        # Parse date
        try:
            exception_date = datetime.strptime(data['date'], '%Y-%m-%d').date()
        except ValueError:
            return jsonify({'error': 'Invalid date format. Use YYYY-MM-DD'}), 400
        
        # Check if exception already exists for this user and date
        existing_exception = ScheduleException.query.filter_by(
            user_id=data['user_id'],
            date=exception_date
        ).first()
        
        if existing_exception:
            return jsonify({'error': 'Exception already exists for this user and date'}), 400
        
        # Create new exception
        exception = ScheduleException(
            user_id=data['user_id'],
            date=exception_date,
            exception_type=data['exception_type'],
            notes=data.get('notes'),
            is_paid=data.get('is_paid', True),
            approved_by=current_user_id,
            created_by=current_user_id
        )
        
        # Handle modified schedule times
        if data['exception_type'] == 'modified_schedule':
            if 'start_time' in data and 'end_time' in data:
                try:
                    exception.start_time = datetime.strptime(data['start_time'], '%H:%M:%S').time()
                    exception.end_time = datetime.strptime(data['end_time'], '%H:%M:%S').time()
                    exception.break_duration_minutes = data.get('break_duration_minutes', 30)
                except ValueError:
                    return jsonify({'error': 'Invalid time format. Use HH:MM:SS'}), 400
        
        db.session.add(exception)
        db.session.commit()
        
        # Log the creation
        audit_log = AuditLog(
            user_id=current_user_id,
            action='create_schedule_exception',
            target_type='schedule_exception',
            target_id=exception.id,
            new_values=json.dumps(exception.to_dict()),
            ip_address=request.remote_addr,
            user_agent=request.headers.get('User-Agent')
        )
        db.session.add(audit_log)
        db.session.commit()
        
        return jsonify({
            'message': 'Schedule exception created successfully',
            'exception': exception.to_dict()
        }), 201
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

