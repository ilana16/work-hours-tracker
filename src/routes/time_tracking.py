from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity, get_jwt
from src.models.user import db, User, TimeEntry, Location, AuditLog
from datetime import datetime, timedelta
import json
import math

time_bp = Blueprint('time', __name__)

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

def calculate_distance(lat1, lon1, lat2, lon2):
    """Calculate distance between two points in meters using Haversine formula"""
    R = 6371000  # Earth's radius in meters
    
    lat1_rad = math.radians(lat1)
    lat2_rad = math.radians(lat2)
    delta_lat = math.radians(lat2 - lat1)
    delta_lon = math.radians(lon2 - lon1)
    
    a = (math.sin(delta_lat / 2) * math.sin(delta_lat / 2) +
         math.cos(lat1_rad) * math.cos(lat2_rad) *
         math.sin(delta_lon / 2) * math.sin(delta_lon / 2))
    
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    distance = R * c
    
    return distance

@time_bp.route('/clock-in', methods=['POST'])
@jwt_required()
def clock_in():
    try:
        user_id = get_jwt_identity()
        user = User.query.get(user_id)
        
        if not user:
            return jsonify({'error': 'User not found'}), 404
        
        # Check if user already has an active time entry
        active_entry = TimeEntry.query.filter_by(
            user_id=user_id,
            clock_out_time=None
        ).first()
        
        if active_entry:
            return jsonify({'error': 'You are already clocked in'}), 400
        
        data = request.get_json()
        latitude = data.get('latitude')
        longitude = data.get('longitude')
        manual_entry = data.get('manual_entry', False)
        project_task = data.get('project_task')
        notes = data.get('notes')
        
        location_id = None
        clock_in_manual = manual_entry
        
        # If GPS coordinates provided, validate location
        if latitude and longitude and not manual_entry:
            if user.assigned_location_id:
                assigned_location = Location.query.get(user.assigned_location_id)
                if assigned_location and assigned_location.is_active:
                    distance = calculate_distance(
                        latitude, longitude,
                        assigned_location.latitude, assigned_location.longitude
                    )
                    
                    if distance <= assigned_location.radius_meters:
                        location_id = assigned_location.id
                    else:
                        return jsonify({
                            'error': 'You are not within the allowed location range',
                            'distance_meters': round(distance, 2),
                            'allowed_radius': assigned_location.radius_meters,
                            'location': assigned_location.to_dict()
                        }), 400
                else:
                    return jsonify({'error': 'No valid assigned location found'}), 400
            else:
                return jsonify({'error': 'No location assigned to your account'}), 400
        elif not manual_entry:
            return jsonify({'error': 'GPS coordinates required or use manual entry'}), 400
        
        # Create time entry
        time_entry = TimeEntry(
            user_id=user_id,
            clock_in_time=datetime.utcnow(),
            clock_in_location_id=location_id,
            clock_in_manual=clock_in_manual,
            project_task=project_task,
            notes=notes
        )
        
        db.session.add(time_entry)
        db.session.commit()
        
        # Log the clock in
        audit_log = AuditLog(
            user_id=user_id,
            action='clock_in',
            target_type='time_entry',
            target_id=time_entry.id,
            new_values=json.dumps(time_entry.to_dict()),
            ip_address=request.remote_addr,
            user_agent=request.headers.get('User-Agent')
        )
        db.session.add(audit_log)
        db.session.commit()
        
        return jsonify({
            'message': 'Clocked in successfully',
            'time_entry': time_entry.to_dict()
        }), 201
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@time_bp.route('/clock-out', methods=['POST'])
@jwt_required()
def clock_out():
    try:
        user_id = get_jwt_identity()
        user = User.query.get(user_id)
        
        if not user:
            return jsonify({'error': 'User not found'}), 404
        
        # Find active time entry
        active_entry = TimeEntry.query.filter_by(
            user_id=user_id,
            clock_out_time=None
        ).first()
        
        if not active_entry:
            return jsonify({'error': 'No active clock-in found'}), 400
        
        data = request.get_json()
        latitude = data.get('latitude')
        longitude = data.get('longitude')
        manual_entry = data.get('manual_entry', False)
        notes = data.get('notes')
        
        location_id = None
        clock_out_manual = manual_entry
        
        # If GPS coordinates provided, validate location
        if latitude and longitude and not manual_entry:
            if user.assigned_location_id:
                assigned_location = Location.query.get(user.assigned_location_id)
                if assigned_location and assigned_location.is_active:
                    distance = calculate_distance(
                        latitude, longitude,
                        assigned_location.latitude, assigned_location.longitude
                    )
                    
                    if distance <= assigned_location.radius_meters:
                        location_id = assigned_location.id
                    else:
                        return jsonify({
                            'error': 'You are not within the allowed location range',
                            'distance_meters': round(distance, 2),
                            'allowed_radius': assigned_location.radius_meters,
                            'location': assigned_location.to_dict()
                        }), 400
        
        old_values = active_entry.to_dict()
        
        # Update time entry
        active_entry.clock_out_time = datetime.utcnow()
        active_entry.clock_out_location_id = location_id
        active_entry.clock_out_manual = clock_out_manual
        active_entry.status = 'completed'
        
        if notes:
            if active_entry.notes:
                active_entry.notes += f"\n\nClock-out notes: {notes}"
            else:
                active_entry.notes = f"Clock-out notes: {notes}"
        
        db.session.commit()
        
        # Log the clock out
        audit_log = AuditLog(
            user_id=user_id,
            action='clock_out',
            target_type='time_entry',
            target_id=active_entry.id,
            old_values=json.dumps(old_values),
            new_values=json.dumps(active_entry.to_dict()),
            ip_address=request.remote_addr,
            user_agent=request.headers.get('User-Agent')
        )
        db.session.add(audit_log)
        db.session.commit()
        
        return jsonify({
            'message': 'Clocked out successfully',
            'time_entry': active_entry.to_dict()
        }), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@time_bp.route('/break-start', methods=['POST'])
@jwt_required()
def start_break():
    try:
        user_id = get_jwt_identity()
        
        # Find active time entry
        active_entry = TimeEntry.query.filter_by(
            user_id=user_id,
            clock_out_time=None
        ).first()
        
        if not active_entry:
            return jsonify({'error': 'No active clock-in found'}), 400
        
        if active_entry.break_start_time and not active_entry.break_end_time:
            return jsonify({'error': 'Break already started'}), 400
        
        old_values = active_entry.to_dict()
        active_entry.break_start_time = datetime.utcnow()
        active_entry.break_end_time = None  # Reset in case of multiple breaks
        
        db.session.commit()
        
        # Log the break start
        audit_log = AuditLog(
            user_id=user_id,
            action='break_start',
            target_type='time_entry',
            target_id=active_entry.id,
            old_values=json.dumps(old_values),
            new_values=json.dumps(active_entry.to_dict()),
            ip_address=request.remote_addr,
            user_agent=request.headers.get('User-Agent')
        )
        db.session.add(audit_log)
        db.session.commit()
        
        return jsonify({
            'message': 'Break started successfully',
            'time_entry': active_entry.to_dict()
        }), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@time_bp.route('/break-end', methods=['POST'])
@jwt_required()
def end_break():
    try:
        user_id = get_jwt_identity()
        
        # Find active time entry
        active_entry = TimeEntry.query.filter_by(
            user_id=user_id,
            clock_out_time=None
        ).first()
        
        if not active_entry:
            return jsonify({'error': 'No active clock-in found'}), 400
        
        if not active_entry.break_start_time:
            return jsonify({'error': 'No break started'}), 400
        
        if active_entry.break_end_time:
            return jsonify({'error': 'Break already ended'}), 400
        
        old_values = active_entry.to_dict()
        active_entry.break_end_time = datetime.utcnow()
        
        # Calculate break duration and add to total
        break_duration = (active_entry.break_end_time - active_entry.break_start_time).total_seconds() / 60
        active_entry.total_break_minutes += int(break_duration)
        
        db.session.commit()
        
        # Log the break end
        audit_log = AuditLog(
            user_id=user_id,
            action='break_end',
            target_type='time_entry',
            target_id=active_entry.id,
            old_values=json.dumps(old_values),
            new_values=json.dumps(active_entry.to_dict()),
            ip_address=request.remote_addr,
            user_agent=request.headers.get('User-Agent')
        )
        db.session.add(audit_log)
        db.session.commit()
        
        return jsonify({
            'message': 'Break ended successfully',
            'time_entry': active_entry.to_dict(),
            'break_duration_minutes': int(break_duration)
        }), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@time_bp.route('/current', methods=['GET'])
@jwt_required()
def get_current_entry():
    try:
        user_id = get_jwt_identity()
        
        active_entry = TimeEntry.query.filter_by(
            user_id=user_id,
            clock_out_time=None
        ).first()
        
        if not active_entry:
            return jsonify({'active_entry': None}), 200
        
        return jsonify({
            'active_entry': active_entry.to_dict()
        }), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@time_bp.route('/entries', methods=['GET'])
@jwt_required()
def get_time_entries():
    try:
        user_id = get_jwt_identity()
        claims = get_jwt()
        
        # Get query parameters
        start_date = request.args.get('start_date')
        end_date = request.args.get('end_date')
        target_user_id = request.args.get('user_id')
        page = int(request.args.get('page', 1))
        per_page = int(request.args.get('per_page', 50))
        
        # Build query
        query = TimeEntry.query
        
        # If management requests specific user or employee requests their own
        if target_user_id:
            if claims.get('role') == 'management':
                query = query.filter_by(user_id=target_user_id)
            elif int(target_user_id) == user_id:
                query = query.filter_by(user_id=user_id)
            else:
                return jsonify({'error': 'Access denied'}), 403
        else:
            # Default to current user for employees
            if claims.get('role') != 'management':
                query = query.filter_by(user_id=user_id)
        
        # Date filtering
        if start_date:
            try:
                start_dt = datetime.fromisoformat(start_date.replace('Z', '+00:00'))
                query = query.filter(TimeEntry.clock_in_time >= start_dt)
            except ValueError:
                return jsonify({'error': 'Invalid start_date format'}), 400
        
        if end_date:
            try:
                end_dt = datetime.fromisoformat(end_date.replace('Z', '+00:00'))
                query = query.filter(TimeEntry.clock_in_time <= end_dt)
            except ValueError:
                return jsonify({'error': 'Invalid end_date format'}), 400
        
        # Order by most recent first
        query = query.order_by(TimeEntry.clock_in_time.desc())
        
        # Paginate
        entries = query.paginate(
            page=page, 
            per_page=per_page, 
            error_out=False
        )
        
        return jsonify({
            'entries': [entry.to_dict() for entry in entries.items],
            'pagination': {
                'page': page,
                'per_page': per_page,
                'total': entries.total,
                'pages': entries.pages,
                'has_next': entries.has_next,
                'has_prev': entries.has_prev
            }
        }), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@time_bp.route('/entries/<int:entry_id>', methods=['GET'])
@jwt_required()
def get_time_entry(entry_id):
    try:
        user_id = get_jwt_identity()
        claims = get_jwt()
        
        entry = TimeEntry.query.get(entry_id)
        if not entry:
            return jsonify({'error': 'Time entry not found'}), 404
        
        # Check access permissions
        if claims.get('role') != 'management' and entry.user_id != user_id:
            return jsonify({'error': 'Access denied'}), 403
        
        return jsonify({'entry': entry.to_dict()}), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@time_bp.route('/entries/<int:entry_id>', methods=['PUT'])
@jwt_required()
@require_management()
def update_time_entry(entry_id):
    try:
        current_user_id = get_jwt_identity()
        entry = TimeEntry.query.get(entry_id)
        
        if not entry:
            return jsonify({'error': 'Time entry not found'}), 404
        
        data = request.get_json()
        old_values = entry.to_dict()
        
        # Update allowed fields
        if 'clock_in_time' in data:
            try:
                entry.clock_in_time = datetime.fromisoformat(data['clock_in_time'].replace('Z', '+00:00'))
            except ValueError:
                return jsonify({'error': 'Invalid clock_in_time format'}), 400
        
        if 'clock_out_time' in data:
            if data['clock_out_time']:
                try:
                    entry.clock_out_time = datetime.fromisoformat(data['clock_out_time'].replace('Z', '+00:00'))
                except ValueError:
                    return jsonify({'error': 'Invalid clock_out_time format'}), 400
            else:
                entry.clock_out_time = None
        
        if 'total_break_minutes' in data:
            entry.total_break_minutes = data['total_break_minutes']
        
        if 'project_task' in data:
            entry.project_task = data['project_task']
        
        if 'notes' in data:
            entry.notes = data['notes']
        
        if 'status' in data:
            entry.status = data['status']
        
        entry.status = 'edited'  # Mark as edited
        db.session.commit()
        
        # Log the update
        audit_log = AuditLog(
            user_id=current_user_id,
            action='update_time_entry',
            target_type='time_entry',
            target_id=entry_id,
            old_values=json.dumps(old_values),
            new_values=json.dumps(entry.to_dict()),
            ip_address=request.remote_addr,
            user_agent=request.headers.get('User-Agent')
        )
        db.session.add(audit_log)
        db.session.commit()
        
        return jsonify({
            'message': 'Time entry updated successfully',
            'entry': entry.to_dict()
        }), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

