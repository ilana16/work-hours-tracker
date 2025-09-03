from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity, get_jwt
from src.models.user import db, User, AuditLog
from datetime import datetime

audit_bp = Blueprint('audit', __name__)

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

@audit_bp.route('/logs', methods=['GET'])
@jwt_required()
@require_management()
def get_audit_logs():
    try:
        # Get query parameters
        user_id = request.args.get('user_id')
        action = request.args.get('action')
        target_type = request.args.get('target_type')
        start_date = request.args.get('start_date')
        end_date = request.args.get('end_date')
        page = int(request.args.get('page', 1))
        per_page = int(request.args.get('per_page', 100))
        
        # Build query
        query = AuditLog.query
        
        # Apply filters
        if user_id:
            query = query.filter_by(user_id=user_id)
        
        if action:
            query = query.filter_by(action=action)
        
        if target_type:
            query = query.filter_by(target_type=target_type)
        
        if start_date:
            try:
                start_dt = datetime.fromisoformat(start_date.replace('Z', '+00:00'))
                query = query.filter(AuditLog.created_at >= start_dt)
            except ValueError:
                return jsonify({'error': 'Invalid start_date format'}), 400
        
        if end_date:
            try:
                end_dt = datetime.fromisoformat(end_date.replace('Z', '+00:00'))
                query = query.filter(AuditLog.created_at <= end_dt)
            except ValueError:
                return jsonify({'error': 'Invalid end_date format'}), 400
        
        # Order by most recent first
        query = query.order_by(AuditLog.created_at.desc())
        
        # Paginate
        logs_page = query.paginate(
            page=page,
            per_page=per_page,
            error_out=False
        )
        
        # Include user information
        logs_data = []
        for log in logs_page.items:
            log_dict = log.to_dict()
            user = User.query.get(log.user_id)
            log_dict['user'] = {
                'id': user.id,
                'username': user.username,
                'first_name': user.first_name,
                'last_name': user.last_name
            } if user else None
            logs_data.append(log_dict)
        
        return jsonify({
            'audit_logs': logs_data,
            'pagination': {
                'page': page,
                'per_page': per_page,
                'total': logs_page.total,
                'pages': logs_page.pages,
                'has_next': logs_page.has_next,
                'has_prev': logs_page.has_prev
            }
        }), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@audit_bp.route('/logs/actions', methods=['GET'])
@jwt_required()
@require_management()
def get_audit_actions():
    try:
        # Get distinct actions from audit logs
        actions = db.session.query(AuditLog.action).distinct().all()
        action_list = [action[0] for action in actions]
        
        return jsonify({
            'actions': sorted(action_list)
        }), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@audit_bp.route('/logs/target-types', methods=['GET'])
@jwt_required()
@require_management()
def get_audit_target_types():
    try:
        # Get distinct target types from audit logs
        target_types = db.session.query(AuditLog.target_type).distinct().all()
        target_type_list = [target_type[0] for target_type in target_types]
        
        return jsonify({
            'target_types': sorted(target_type_list)
        }), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@audit_bp.route('/logs/summary', methods=['GET'])
@jwt_required()
@require_management()
def get_audit_summary():
    try:
        # Get query parameters for date filtering
        start_date = request.args.get('start_date')
        end_date = request.args.get('end_date')
        
        # Build base query
        query = AuditLog.query
        
        # Apply date filters
        if start_date:
            try:
                start_dt = datetime.fromisoformat(start_date.replace('Z', '+00:00'))
                query = query.filter(AuditLog.created_at >= start_dt)
            except ValueError:
                return jsonify({'error': 'Invalid start_date format'}), 400
        
        if end_date:
            try:
                end_dt = datetime.fromisoformat(end_date.replace('Z', '+00:00'))
                query = query.filter(AuditLog.created_at <= end_dt)
            except ValueError:
                return jsonify({'error': 'Invalid end_date format'}), 400
        
        # Get total count
        total_logs = query.count()
        
        # Get action counts
        action_counts = db.session.query(
            AuditLog.action,
            db.func.count(AuditLog.id).label('count')
        )
        
        if start_date:
            start_dt = datetime.fromisoformat(start_date.replace('Z', '+00:00'))
            action_counts = action_counts.filter(AuditLog.created_at >= start_dt)
        
        if end_date:
            end_dt = datetime.fromisoformat(end_date.replace('Z', '+00:00'))
            action_counts = action_counts.filter(AuditLog.created_at <= end_dt)
        
        action_counts = action_counts.group_by(AuditLog.action).all()
        
        # Get user activity counts
        user_activity = db.session.query(
            AuditLog.user_id,
            db.func.count(AuditLog.id).label('count')
        )
        
        if start_date:
            start_dt = datetime.fromisoformat(start_date.replace('Z', '+00:00'))
            user_activity = user_activity.filter(AuditLog.created_at >= start_dt)
        
        if end_date:
            end_dt = datetime.fromisoformat(end_date.replace('Z', '+00:00'))
            user_activity = user_activity.filter(AuditLog.created_at <= end_dt)
        
        user_activity = user_activity.group_by(AuditLog.user_id).order_by(
            db.func.count(AuditLog.id).desc()
        ).limit(10).all()
        
        # Get user details for activity summary
        user_activity_data = []
        for user_id, count in user_activity:
            user = User.query.get(user_id)
            user_activity_data.append({
                'user_id': user_id,
                'username': user.username if user else 'Unknown',
                'full_name': f"{user.first_name} {user.last_name}" if user else 'Unknown',
                'activity_count': count
            })
        
        return jsonify({
            'summary': {
                'total_logs': total_logs,
                'date_range': {
                    'start': start_date,
                    'end': end_date
                },
                'action_counts': [
                    {'action': action, 'count': count}
                    for action, count in action_counts
                ],
                'top_users_by_activity': user_activity_data
            }
        }), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

