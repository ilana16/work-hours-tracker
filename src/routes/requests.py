from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity, get_jwt
from src.models.user import db, User, Request, TimeEntry, Notification, AuditLog
from datetime import datetime
import json

requests_bp = Blueprint('requests', __name__)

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

def create_notification(user_id, title, message, notification_type, related_request_id=None):
    """Helper function to create notifications"""
    notification = Notification(
        user_id=user_id,
        title=title,
        message=message,
        notification_type=notification_type,
        related_request_id=related_request_id
    )
    db.session.add(notification)
    return notification

@requests_bp.route('', methods=['GET'])
@jwt_required()
def get_requests():
    try:
        user_id = get_jwt_identity()
        claims = get_jwt()
        
        # Get query parameters
        status = request.args.get('status')
        request_type = request.args.get('request_type')
        target_user_id = request.args.get('user_id')
        page = int(request.args.get('page', 1))
        per_page = int(request.args.get('per_page', 50))
        
        # Build query
        query = Request.query
        
        # Filter by user role
        if claims.get('role') == 'management':
            # Management can see all requests or filter by user
            if target_user_id:
                query = query.filter_by(user_id=target_user_id)
        else:
            # Employees can only see their own requests
            query = query.filter_by(user_id=user_id)
        
        # Additional filters
        if status:
            query = query.filter_by(status=status)
        
        if request_type:
            query = query.filter_by(request_type=request_type)
        
        # Order by most recent first
        query = query.order_by(Request.created_at.desc())
        
        # Paginate
        requests_page = query.paginate(
            page=page,
            per_page=per_page,
            error_out=False
        )
        
        # Include user information for management
        requests_data = []
        for req in requests_page.items:
            req_dict = req.to_dict()
            if claims.get('role') == 'management':
                user = User.query.get(req.user_id)
                req_dict['user'] = {
                    'id': user.id,
                    'username': user.username,
                    'first_name': user.first_name,
                    'last_name': user.last_name
                } if user else None
            requests_data.append(req_dict)
        
        return jsonify({
            'requests': requests_data,
            'pagination': {
                'page': page,
                'per_page': per_page,
                'total': requests_page.total,
                'pages': requests_page.pages,
                'has_next': requests_page.has_next,
                'has_prev': requests_page.has_prev
            }
        }), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@requests_bp.route('', methods=['POST'])
@jwt_required()
def create_request():
    try:
        user_id = get_jwt_identity()
        data = request.get_json()
        
        request_type = data.get('request_type')
        if request_type not in ['write_in', 'edit']:
            return jsonify({'error': 'Request type must be either write_in or edit'}), 400
        
        reason = data.get('reason')
        if not reason:
            return jsonify({'error': 'Reason is required'}), 400
        
        # Create request object
        new_request = Request(
            user_id=user_id,
            request_type=request_type,
            reason=reason
        )
        
        # Handle write-in request
        if request_type == 'write_in':
            required_fields = ['requested_clock_in', 'requested_clock_out']
            for field in required_fields:
                if not data.get(field):
                    return jsonify({'error': f'{field} is required for write-in requests'}), 400
            
            try:
                new_request.requested_clock_in = datetime.fromisoformat(
                    data['requested_clock_in'].replace('Z', '+00:00')
                )
                new_request.requested_clock_out = datetime.fromisoformat(
                    data['requested_clock_out'].replace('Z', '+00:00')
                )
            except ValueError:
                return jsonify({'error': 'Invalid datetime format'}), 400
            
            # Validate that clock_out is after clock_in
            if new_request.requested_clock_out <= new_request.requested_clock_in:
                return jsonify({'error': 'Clock out time must be after clock in time'}), 400
            
            if 'requested_break_minutes' in data:
                new_request.requested_break_minutes = data['requested_break_minutes']
            
            if 'project_task' in data:
                new_request.project_task = data['project_task']
        
        # Handle edit request
        elif request_type == 'edit':
            time_entry_id = data.get('time_entry_id')
            if not time_entry_id:
                return jsonify({'error': 'time_entry_id is required for edit requests'}), 400
            
            # Verify the time entry exists and belongs to the user
            time_entry = TimeEntry.query.get(time_entry_id)
            if not time_entry:
                return jsonify({'error': 'Time entry not found'}), 404
            
            if time_entry.user_id != user_id:
                return jsonify({'error': 'You can only edit your own time entries'}), 403
            
            new_request.time_entry_id = time_entry_id
            
            # Optional fields for edit requests
            if 'requested_clock_in' in data and data['requested_clock_in']:
                try:
                    new_request.requested_clock_in = datetime.fromisoformat(
                        data['requested_clock_in'].replace('Z', '+00:00')
                    )
                except ValueError:
                    return jsonify({'error': 'Invalid requested_clock_in format'}), 400
            
            if 'requested_clock_out' in data and data['requested_clock_out']:
                try:
                    new_request.requested_clock_out = datetime.fromisoformat(
                        data['requested_clock_out'].replace('Z', '+00:00')
                    )
                except ValueError:
                    return jsonify({'error': 'Invalid requested_clock_out format'}), 400
            
            if 'requested_break_minutes' in data:
                new_request.requested_break_minutes = data['requested_break_minutes']
            
            if 'project_task' in data:
                new_request.project_task = data['project_task']
        
        db.session.add(new_request)
        db.session.commit()
        
        # Create notification for management
        management_users = User.query.filter_by(role='management', is_active=True).all()
        user = User.query.get(user_id)
        
        for manager in management_users:
            create_notification(
                user_id=manager.id,
                title=f'New {request_type.replace("_", " ").title()} Request',
                message=f'{user.first_name} {user.last_name} has submitted a {request_type.replace("_", " ")} request.',
                notification_type='new_request',
                related_request_id=new_request.id
            )
        
        # Log the request creation
        audit_log = AuditLog(
            user_id=user_id,
            action='create_request',
            target_type='request',
            target_id=new_request.id,
            new_values=json.dumps(new_request.to_dict()),
            ip_address=request.remote_addr,
            user_agent=request.headers.get('User-Agent')
        )
        db.session.add(audit_log)
        db.session.commit()
        
        return jsonify({
            'message': 'Request created successfully',
            'request': new_request.to_dict()
        }), 201
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@requests_bp.route('/<int:request_id>', methods=['GET'])
@jwt_required()
def get_request(request_id):
    try:
        user_id = get_jwt_identity()
        claims = get_jwt()
        
        req = Request.query.get(request_id)
        if not req:
            return jsonify({'error': 'Request not found'}), 404
        
        # Check access permissions
        if claims.get('role') != 'management' and req.user_id != user_id:
            return jsonify({'error': 'Access denied'}), 403
        
        req_dict = req.to_dict()
        
        # Include additional information for management
        if claims.get('role') == 'management':
            user = User.query.get(req.user_id)
            req_dict['user'] = {
                'id': user.id,
                'username': user.username,
                'first_name': user.first_name,
                'last_name': user.last_name
            } if user else None
            
            if req.time_entry_id:
                time_entry = TimeEntry.query.get(req.time_entry_id)
                req_dict['time_entry'] = time_entry.to_dict() if time_entry else None
        
        return jsonify({'request': req_dict}), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@requests_bp.route('/<int:request_id>/approve', methods=['PUT'])
@jwt_required()
@require_management()
def approve_request(request_id):
    try:
        current_user_id = get_jwt_identity()
        req = Request.query.get(request_id)
        
        if not req:
            return jsonify({'error': 'Request not found'}), 404
        
        if req.status != 'pending':
            return jsonify({'error': 'Request is not pending'}), 400
        
        data = request.get_json()
        review_notes = data.get('review_notes', '')
        
        old_values = req.to_dict()
        
        # Update request status
        req.status = 'approved'
        req.reviewed_by = current_user_id
        req.reviewed_at = datetime.utcnow()
        req.review_notes = review_notes
        
        # Process the approved request
        if req.request_type == 'write_in':
            # Create new time entry
            time_entry = TimeEntry(
                user_id=req.user_id,
                clock_in_time=req.requested_clock_in,
                clock_out_time=req.requested_clock_out,
                total_break_minutes=req.requested_break_minutes or 0,
                project_task=req.project_task,
                notes=f"Write-in request approved by management. Reason: {req.reason}",
                status='completed',
                clock_in_manual=True,
                clock_out_manual=True
            )
            db.session.add(time_entry)
            
        elif req.request_type == 'edit' and req.time_entry_id:
            # Update existing time entry
            time_entry = TimeEntry.query.get(req.time_entry_id)
            if time_entry:
                if req.requested_clock_in:
                    time_entry.clock_in_time = req.requested_clock_in
                if req.requested_clock_out:
                    time_entry.clock_out_time = req.requested_clock_out
                if req.requested_break_minutes is not None:
                    time_entry.total_break_minutes = req.requested_break_minutes
                if req.project_task:
                    time_entry.project_task = req.project_task
                
                # Add note about the edit
                edit_note = f"Edited by management (approved request). Reason: {req.reason}"
                if time_entry.notes:
                    time_entry.notes += f"\n\n{edit_note}"
                else:
                    time_entry.notes = edit_note
                
                time_entry.status = 'edited'
        
        db.session.commit()
        
        # Create notification for the employee
        user = User.query.get(req.user_id)
        create_notification(
            user_id=req.user_id,
            title='Request Approved',
            message=f'Your {req.request_type.replace("_", " ")} request has been approved.',
            notification_type='request_approved',
            related_request_id=req.id
        )
        
        # Log the approval
        audit_log = AuditLog(
            user_id=current_user_id,
            action='approve_request',
            target_type='request',
            target_id=request_id,
            old_values=json.dumps(old_values),
            new_values=json.dumps(req.to_dict()),
            ip_address=request.remote_addr,
            user_agent=request.headers.get('User-Agent')
        )
        db.session.add(audit_log)
        db.session.commit()
        
        return jsonify({
            'message': 'Request approved successfully',
            'request': req.to_dict()
        }), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@requests_bp.route('/<int:request_id>/deny', methods=['PUT'])
@jwt_required()
@require_management()
def deny_request(request_id):
    try:
        current_user_id = get_jwt_identity()
        req = Request.query.get(request_id)
        
        if not req:
            return jsonify({'error': 'Request not found'}), 404
        
        if req.status != 'pending':
            return jsonify({'error': 'Request is not pending'}), 400
        
        data = request.get_json()
        review_notes = data.get('review_notes', '')
        
        if not review_notes:
            return jsonify({'error': 'Review notes are required when denying a request'}), 400
        
        old_values = req.to_dict()
        
        # Update request status
        req.status = 'denied'
        req.reviewed_by = current_user_id
        req.reviewed_at = datetime.utcnow()
        req.review_notes = review_notes
        
        db.session.commit()
        
        # Create notification for the employee
        create_notification(
            user_id=req.user_id,
            title='Request Denied',
            message=f'Your {req.request_type.replace("_", " ")} request has been denied. Reason: {review_notes}',
            notification_type='request_denied',
            related_request_id=req.id
        )
        
        # Log the denial
        audit_log = AuditLog(
            user_id=current_user_id,
            action='deny_request',
            target_type='request',
            target_id=request_id,
            old_values=json.dumps(old_values),
            new_values=json.dumps(req.to_dict()),
            ip_address=request.remote_addr,
            user_agent=request.headers.get('User-Agent')
        )
        db.session.add(audit_log)
        db.session.commit()
        
        return jsonify({
            'message': 'Request denied successfully',
            'request': req.to_dict()
        }), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

