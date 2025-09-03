from flask import Blueprint, request, jsonify, make_response
from flask_jwt_extended import jwt_required, get_jwt_identity, get_jwt
from src.models.user import db, User, TimeEntry, Location
from datetime import datetime, timedelta
import csv
import io
import json

export_bp = Blueprint('export', __name__)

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

@export_bp.route('/timesheet', methods=['GET'])
@jwt_required()
def export_timesheet():
    try:
        user_id = get_jwt_identity()
        claims = get_jwt()
        
        # Get query parameters
        start_date = request.args.get('start_date')
        end_date = request.args.get('end_date')
        target_user_id = request.args.get('user_id')
        format_type = request.args.get('format', 'csv').lower()
        
        if format_type not in ['csv', 'json']:
            return jsonify({'error': 'Format must be csv or json'}), 400
        
        # Build query
        query = TimeEntry.query
        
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
        
        # Order by date
        query = query.order_by(TimeEntry.clock_in_time.asc())
        
        # Get entries
        entries = query.all()
        
        if not entries:
            return jsonify({'error': 'No time entries found for the specified criteria'}), 404
        
        # Prepare data
        export_data = []
        total_hours = 0
        total_break_minutes = 0
        
        for entry in entries:
            # Get user info
            user = User.query.get(entry.user_id)
            
            # Calculate work duration
            work_duration_hours = 0
            if entry.clock_out_time:
                total_minutes = (entry.clock_out_time - entry.clock_in_time).total_seconds() / 60
                work_minutes = total_minutes - (entry.total_break_minutes or 0)
                work_duration_hours = work_minutes / 60
                total_hours += work_duration_hours
            
            total_break_minutes += entry.total_break_minutes or 0
            
            # Get location info
            clock_in_location = Location.query.get(entry.clock_in_location_id) if entry.clock_in_location_id else None
            clock_out_location = Location.query.get(entry.clock_out_location_id) if entry.clock_out_location_id else None
            
            entry_data = {
                'entry_id': entry.id,
                'employee_name': f"{user.first_name} {user.last_name}" if user else 'Unknown',
                'username': user.username if user else 'Unknown',
                'date': entry.clock_in_time.strftime('%Y-%m-%d'),
                'clock_in_time': entry.clock_in_time.strftime('%Y-%m-%d %H:%M:%S'),
                'clock_out_time': entry.clock_out_time.strftime('%Y-%m-%d %H:%M:%S') if entry.clock_out_time else 'Not clocked out',
                'work_duration_hours': round(work_duration_hours, 2),
                'break_minutes': entry.total_break_minutes or 0,
                'clock_in_location': clock_in_location.name if clock_in_location else 'Manual entry',
                'clock_out_location': clock_out_location.name if clock_out_location else 'Manual entry',
                'clock_in_manual': entry.clock_in_manual,
                'clock_out_manual': entry.clock_out_manual,
                'project_task': entry.project_task or '',
                'notes': entry.notes or '',
                'status': entry.status
            }
            export_data.append(entry_data)
        
        # Add summary
        summary = {
            'total_entries': len(entries),
            'total_work_hours': round(total_hours, 2),
            'total_break_hours': round(total_break_minutes / 60, 2),
            'date_range': {
                'start': entries[0].clock_in_time.strftime('%Y-%m-%d') if entries else None,
                'end': entries[-1].clock_in_time.strftime('%Y-%m-%d') if entries else None
            }
        }
        
        if format_type == 'json':
            return jsonify({
                'timesheet_data': export_data,
                'summary': summary,
                'exported_at': datetime.utcnow().isoformat(),
                'exported_by': user_id
            }), 200
        
        elif format_type == 'csv':
            # Create CSV
            output = io.StringIO()
            writer = csv.DictWriter(output, fieldnames=[
                'entry_id', 'employee_name', 'username', 'date', 'clock_in_time', 
                'clock_out_time', 'work_duration_hours', 'break_minutes',
                'clock_in_location', 'clock_out_location', 'clock_in_manual', 
                'clock_out_manual', 'project_task', 'notes', 'status'
            ])
            
            writer.writeheader()
            writer.writerows(export_data)
            
            # Add summary at the end
            writer.writerow({})
            writer.writerow({'entry_id': 'SUMMARY'})
            writer.writerow({'entry_id': 'Total Entries', 'employee_name': summary['total_entries']})
            writer.writerow({'entry_id': 'Total Work Hours', 'employee_name': summary['total_work_hours']})
            writer.writerow({'entry_id': 'Total Break Hours', 'employee_name': summary['total_break_hours']})
            
            output.seek(0)
            
            # Create response
            response = make_response(output.getvalue())
            response.headers['Content-Type'] = 'text/csv'
            response.headers['Content-Disposition'] = f'attachment; filename=timesheet_{datetime.now().strftime("%Y%m%d_%H%M%S")}.csv'
            
            return response
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@export_bp.route('/calendar', methods=['GET'])
@jwt_required()
def export_calendar():
    try:
        user_id = get_jwt_identity()
        claims = get_jwt()
        
        # Get query parameters
        start_date = request.args.get('start_date')
        end_date = request.args.get('end_date')
        target_user_id = request.args.get('user_id')
        
        # Build query
        query = TimeEntry.query
        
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
        
        # Get entries
        entries = query.all()
        
        # Group entries by date
        calendar_data = {}
        
        for entry in entries:
            date_key = entry.clock_in_time.strftime('%Y-%m-%d')
            
            if date_key not in calendar_data:
                calendar_data[date_key] = {
                    'date': date_key,
                    'entries': [],
                    'total_work_hours': 0,
                    'total_break_minutes': 0
                }
            
            # Calculate work duration
            work_duration_hours = 0
            if entry.clock_out_time:
                total_minutes = (entry.clock_out_time - entry.clock_in_time).total_seconds() / 60
                work_minutes = total_minutes - (entry.total_break_minutes or 0)
                work_duration_hours = work_minutes / 60
            
            # Get user info
            user = User.query.get(entry.user_id)
            
            entry_info = {
                'id': entry.id,
                'employee_name': f"{user.first_name} {user.last_name}" if user else 'Unknown',
                'clock_in_time': entry.clock_in_time.strftime('%H:%M:%S'),
                'clock_out_time': entry.clock_out_time.strftime('%H:%M:%S') if entry.clock_out_time else None,
                'work_duration_hours': round(work_duration_hours, 2),
                'break_minutes': entry.total_break_minutes or 0,
                'project_task': entry.project_task,
                'status': entry.status
            }
            
            calendar_data[date_key]['entries'].append(entry_info)
            calendar_data[date_key]['total_work_hours'] += work_duration_hours
            calendar_data[date_key]['total_break_minutes'] += entry.total_break_minutes or 0
        
        # Round totals
        for date_data in calendar_data.values():
            date_data['total_work_hours'] = round(date_data['total_work_hours'], 2)
            date_data['total_break_hours'] = round(date_data['total_break_minutes'] / 60, 2)
        
        # Convert to list and sort by date
        calendar_list = list(calendar_data.values())
        calendar_list.sort(key=lambda x: x['date'])
        
        return jsonify({
            'calendar_data': calendar_list,
            'date_range': {
                'start': start_date,
                'end': end_date
            },
            'exported_at': datetime.utcnow().isoformat(),
            'exported_by': user_id
        }), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

