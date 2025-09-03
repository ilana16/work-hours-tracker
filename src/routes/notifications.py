from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from src.models.user import db, Notification, AuditLog
import json

notifications_bp = Blueprint('notifications', __name__)

@notifications_bp.route('', methods=['GET'])
@jwt_required()
def get_notifications():
    try:
        user_id = get_jwt_identity()
        
        # Get query parameters
        is_read = request.args.get('is_read')
        notification_type = request.args.get('notification_type')
        page = int(request.args.get('page', 1))
        per_page = int(request.args.get('per_page', 50))
        
        # Build query
        query = Notification.query.filter_by(user_id=user_id)
        
        # Additional filters
        if is_read is not None:
            is_read_bool = is_read.lower() == 'true'
            query = query.filter_by(is_read=is_read_bool)
        
        if notification_type:
            query = query.filter_by(notification_type=notification_type)
        
        # Order by most recent first
        query = query.order_by(Notification.created_at.desc())
        
        # Paginate
        notifications_page = query.paginate(
            page=page,
            per_page=per_page,
            error_out=False
        )
        
        # Get unread count
        unread_count = Notification.query.filter_by(
            user_id=user_id,
            is_read=False
        ).count()
        
        return jsonify({
            'notifications': [notification.to_dict() for notification in notifications_page.items],
            'unread_count': unread_count,
            'pagination': {
                'page': page,
                'per_page': per_page,
                'total': notifications_page.total,
                'pages': notifications_page.pages,
                'has_next': notifications_page.has_next,
                'has_prev': notifications_page.has_prev
            }
        }), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@notifications_bp.route('/<int:notification_id>/read', methods=['PUT'])
@jwt_required()
def mark_notification_read(notification_id):
    try:
        user_id = get_jwt_identity()
        
        notification = Notification.query.filter_by(
            id=notification_id,
            user_id=user_id
        ).first()
        
        if not notification:
            return jsonify({'error': 'Notification not found'}), 404
        
        if notification.is_read:
            return jsonify({'message': 'Notification already marked as read'}), 200
        
        old_values = notification.to_dict()
        notification.is_read = True
        db.session.commit()
        
        # Log the action
        audit_log = AuditLog(
            user_id=user_id,
            action='mark_notification_read',
            target_type='notification',
            target_id=notification_id,
            old_values=json.dumps(old_values),
            new_values=json.dumps(notification.to_dict()),
            ip_address=request.remote_addr,
            user_agent=request.headers.get('User-Agent')
        )
        db.session.add(audit_log)
        db.session.commit()
        
        return jsonify({
            'message': 'Notification marked as read',
            'notification': notification.to_dict()
        }), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@notifications_bp.route('/read-all', methods=['PUT'])
@jwt_required()
def mark_all_notifications_read():
    try:
        user_id = get_jwt_identity()
        
        # Get all unread notifications for the user
        unread_notifications = Notification.query.filter_by(
            user_id=user_id,
            is_read=False
        ).all()
        
        if not unread_notifications:
            return jsonify({'message': 'No unread notifications found'}), 200
        
        # Mark all as read
        notification_ids = []
        for notification in unread_notifications:
            notification.is_read = True
            notification_ids.append(notification.id)
        
        db.session.commit()
        
        # Log the action
        audit_log = AuditLog(
            user_id=user_id,
            action='mark_all_notifications_read',
            target_type='notification',
            target_id=0,  # Use 0 for bulk operations
            new_values=json.dumps({'marked_read_ids': notification_ids}),
            ip_address=request.remote_addr,
            user_agent=request.headers.get('User-Agent')
        )
        db.session.add(audit_log)
        db.session.commit()
        
        return jsonify({
            'message': f'Marked {len(notification_ids)} notifications as read',
            'marked_count': len(notification_ids)
        }), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@notifications_bp.route('/unread-count', methods=['GET'])
@jwt_required()
def get_unread_count():
    try:
        user_id = get_jwt_identity()
        
        unread_count = Notification.query.filter_by(
            user_id=user_id,
            is_read=False
        ).count()
        
        return jsonify({
            'unread_count': unread_count
        }), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

