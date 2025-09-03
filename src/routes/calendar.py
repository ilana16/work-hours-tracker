from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity, get_jwt
from src.models.user import db, User, TimeEntry
from src.models.schedule import WorkSchedule, ScheduleException
from datetime import datetime, date, timedelta
from sqlalchemy import and_, or_

calendar_bp = Blueprint('calendar', __name__)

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

def calculate_work_hours(clock_in, clock_out, break_minutes=0):
    """Calculate work hours between two datetime objects"""
    if not clock_in or not clock_out:
        return 0
    
    total_minutes = (clock_out - clock_in).total_seconds() / 60
    work_minutes = total_minutes - (break_minutes or 0)
    return max(0, work_minutes / 60)

def get_expected_hours_for_date(user_id, target_date):
    """Get expected work hours for a user on a specific date"""
    # Check for schedule exceptions first
    exception = ScheduleException.query.filter_by(
        user_id=user_id,
        date=target_date
    ).first()
    
    if exception:
        if exception.exception_type == 'modified_schedule':
            return exception.get_expected_hours()
        elif exception.exception_type in ['holiday', 'vacation', 'sick', 'personal']:
            return 0  # No work expected on these days
    
    # Get regular schedule for the day of week
    day_of_week = target_date.weekday()  # 0=Monday, 6=Sunday
    schedule = WorkSchedule.query.filter_by(
        user_id=user_id,
        day_of_week=day_of_week,
        is_active=True
    ).first()
    
    if schedule:
        return schedule.get_expected_hours()
    
    return 0  # No schedule defined

def get_attendance_status(expected_hours, actual_hours, tolerance=0.25):
    """Determine attendance status based on expected vs actual hours"""
    if expected_hours == 0:
        return 'not_scheduled'  # Gray - no work expected
    
    if actual_hours == 0:
        return 'absent'  # Red - expected to work but didn't
    
    # Allow some tolerance (e.g., 15 minutes = 0.25 hours)
    if actual_hours >= (expected_hours - tolerance):
        return 'present'  # Green - met expectations
    else:
        return 'partial'  # Yellow/Orange - worked but less than expected

@calendar_bp.route('/employee/<int:user_id>', methods=['GET'])
@jwt_required()
def get_employee_calendar(user_id):
    try:
        current_user_id = get_jwt_identity()
        claims = get_jwt()
        
        # Check access permissions
        if claims.get('role') != 'management' and current_user_id != user_id:
            return jsonify({'error': 'Access denied'}), 403
        
        # Get query parameters
        start_date_str = request.args.get('start_date')
        end_date_str = request.args.get('end_date')
        
        if not start_date_str or not end_date_str:
            return jsonify({'error': 'start_date and end_date are required'}), 400
        
        try:
            start_date = datetime.strptime(start_date_str, '%Y-%m-%d').date()
            end_date = datetime.strptime(end_date_str, '%Y-%m-%d').date()
        except ValueError:
            return jsonify({'error': 'Invalid date format. Use YYYY-MM-DD'}), 400
        
        # Validate date range
        if end_date < start_date:
            return jsonify({'error': 'end_date must be after start_date'}), 400
        
        if (end_date - start_date).days > 365:
            return jsonify({'error': 'Date range cannot exceed 365 days'}), 400
        
        # Get user info
        user = User.query.get(user_id)
        if not user:
            return jsonify({'error': 'User not found'}), 404
        
        # Get time entries for the date range
        time_entries = TimeEntry.query.filter(
            and_(
                TimeEntry.user_id == user_id,
                TimeEntry.clock_in_time >= datetime.combine(start_date, datetime.min.time()),
                TimeEntry.clock_in_time <= datetime.combine(end_date, datetime.max.time())
            )
        ).all()
        
        # Group time entries by date
        entries_by_date = {}
        for entry in time_entries:
            entry_date = entry.clock_in_time.date()
            if entry_date not in entries_by_date:
                entries_by_date[entry_date] = []
            entries_by_date[entry_date].append(entry)
        
        # Generate calendar data
        calendar_data = []
        current_date = start_date
        
        while current_date <= end_date:
            # Get expected hours for this date
            expected_hours = get_expected_hours_for_date(user_id, current_date)
            
            # Calculate actual hours worked
            actual_hours = 0
            entries_for_date = entries_by_date.get(current_date, [])
            
            for entry in entries_for_date:
                if entry.clock_out_time:
                    actual_hours += calculate_work_hours(
                        entry.clock_in_time,
                        entry.clock_out_time,
                        entry.total_break_minutes
                    )
            
            # Determine attendance status
            status = get_attendance_status(expected_hours, actual_hours)
            
            # Get schedule exception info
            exception = ScheduleException.query.filter_by(
                user_id=user_id,
                date=current_date
            ).first()
            
            day_data = {
                'date': current_date.isoformat(),
                'day_of_week': current_date.weekday(),
                'day_name': current_date.strftime('%A'),
                'expected_hours': round(expected_hours, 2),
                'actual_hours': round(actual_hours, 2),
                'status': status,
                'entries': [entry.to_dict() for entry in entries_for_date],
                'exception': exception.to_dict() if exception else None
            }
            
            calendar_data.append(day_data)
            current_date += timedelta(days=1)
        
        # Calculate summary statistics
        total_expected = sum(day['expected_hours'] for day in calendar_data)
        total_actual = sum(day['actual_hours'] for day in calendar_data)
        
        present_days = len([day for day in calendar_data if day['status'] == 'present'])
        absent_days = len([day for day in calendar_data if day['status'] == 'absent'])
        partial_days = len([day for day in calendar_data if day['status'] == 'partial'])
        not_scheduled_days = len([day for day in calendar_data if day['status'] == 'not_scheduled'])
        
        summary = {
            'total_expected_hours': round(total_expected, 2),
            'total_actual_hours': round(total_actual, 2),
            'attendance_rate': round((present_days / max(1, present_days + absent_days + partial_days)) * 100, 1),
            'present_days': present_days,
            'absent_days': absent_days,
            'partial_days': partial_days,
            'not_scheduled_days': not_scheduled_days,
            'total_days': len(calendar_data)
        }
        
        return jsonify({
            'user': {
                'id': user.id,
                'username': user.username,
                'first_name': user.first_name,
                'last_name': user.last_name
            },
            'date_range': {
                'start_date': start_date.isoformat(),
                'end_date': end_date.isoformat()
            },
            'calendar_data': calendar_data,
            'summary': summary
        }), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@calendar_bp.route('/team', methods=['GET'])
@jwt_required()
@require_management()
def get_team_calendar():
    try:
        # Get query parameters
        start_date_str = request.args.get('start_date')
        end_date_str = request.args.get('end_date')
        
        if not start_date_str or not end_date_str:
            return jsonify({'error': 'start_date and end_date are required'}), 400
        
        try:
            start_date = datetime.strptime(start_date_str, '%Y-%m-%d').date()
            end_date = datetime.strptime(end_date_str, '%Y-%m-%d').date()
        except ValueError:
            return jsonify({'error': 'Invalid date format. Use YYYY-MM-DD'}), 400
        
        # Validate date range
        if end_date < start_date:
            return jsonify({'error': 'end_date must be after start_date'}), 400
        
        if (end_date - start_date).days > 90:
            return jsonify({'error': 'Date range cannot exceed 90 days for team calendar'}), 400
        
        # Get all active employees
        employees = User.query.filter_by(role='employee', is_active=True).all()
        
        team_calendar = []
        
        for employee in employees:
            # Get time entries for this employee in the date range
            time_entries = TimeEntry.query.filter(
                and_(
                    TimeEntry.user_id == employee.id,
                    TimeEntry.clock_in_time >= datetime.combine(start_date, datetime.min.time()),
                    TimeEntry.clock_in_time <= datetime.combine(end_date, datetime.max.time())
                )
            ).all()
            
            # Group time entries by date
            entries_by_date = {}
            for entry in time_entries:
                entry_date = entry.clock_in_time.date()
                if entry_date not in entries_by_date:
                    entries_by_date[entry_date] = []
                entries_by_date[entry_date].append(entry)
            
            # Generate calendar data for this employee
            employee_calendar = []
            current_date = start_date
            
            while current_date <= end_date:
                # Get expected hours for this date
                expected_hours = get_expected_hours_for_date(employee.id, current_date)
                
                # Calculate actual hours worked
                actual_hours = 0
                entries_for_date = entries_by_date.get(current_date, [])
                
                for entry in entries_for_date:
                    if entry.clock_out_time:
                        actual_hours += calculate_work_hours(
                            entry.clock_in_time,
                            entry.clock_out_time,
                            entry.total_break_minutes
                        )
                
                # Determine attendance status
                status = get_attendance_status(expected_hours, actual_hours)
                
                day_data = {
                    'date': current_date.isoformat(),
                    'expected_hours': round(expected_hours, 2),
                    'actual_hours': round(actual_hours, 2),
                    'status': status
                }
                
                employee_calendar.append(day_data)
                current_date += timedelta(days=1)
            
            # Calculate summary for this employee
            total_expected = sum(day['expected_hours'] for day in employee_calendar)
            total_actual = sum(day['actual_hours'] for day in employee_calendar)
            
            present_days = len([day for day in employee_calendar if day['status'] == 'present'])
            absent_days = len([day for day in employee_calendar if day['status'] == 'absent'])
            partial_days = len([day for day in employee_calendar if day['status'] == 'partial'])
            
            employee_data = {
                'employee': {
                    'id': employee.id,
                    'username': employee.username,
                    'first_name': employee.first_name,
                    'last_name': employee.last_name
                },
                'calendar_data': employee_calendar,
                'summary': {
                    'total_expected_hours': round(total_expected, 2),
                    'total_actual_hours': round(total_actual, 2),
                    'attendance_rate': round((present_days / max(1, present_days + absent_days + partial_days)) * 100, 1),
                    'present_days': present_days,
                    'absent_days': absent_days,
                    'partial_days': partial_days
                }
            }
            
            team_calendar.append(employee_data)
        
        # Calculate team summary
        team_total_expected = sum(emp['summary']['total_expected_hours'] for emp in team_calendar)
        team_total_actual = sum(emp['summary']['total_actual_hours'] for emp in team_calendar)
        team_present_days = sum(emp['summary']['present_days'] for emp in team_calendar)
        team_absent_days = sum(emp['summary']['absent_days'] for emp in team_calendar)
        team_partial_days = sum(emp['summary']['partial_days'] for emp in team_calendar)
        
        team_summary = {
            'total_expected_hours': round(team_total_expected, 2),
            'total_actual_hours': round(team_total_actual, 2),
            'overall_attendance_rate': round((team_present_days / max(1, team_present_days + team_absent_days + team_partial_days)) * 100, 1),
            'total_employees': len(employees),
            'total_present_days': team_present_days,
            'total_absent_days': team_absent_days,
            'total_partial_days': team_partial_days
        }
        
        return jsonify({
            'date_range': {
                'start_date': start_date.isoformat(),
                'end_date': end_date.isoformat()
            },
            'team_calendar': team_calendar,
            'team_summary': team_summary
        }), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@calendar_bp.route('/status-legend', methods=['GET'])
@jwt_required()
def get_status_legend():
    """Get the legend for calendar status colors"""
    return jsonify({
        'status_legend': {
            'present': {
                'color': 'green',
                'description': 'Met or exceeded expected work hours'
            },
            'partial': {
                'color': 'yellow',
                'description': 'Worked but less than expected hours'
            },
            'absent': {
                'color': 'red',
                'description': 'Expected to work but no time recorded'
            },
            'not_scheduled': {
                'color': 'gray',
                'description': 'No work scheduled for this day'
            }
        }
    }), 200

