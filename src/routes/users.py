from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity, get_jwt
from src.models.user import db, User, AuditLog
from datetime import datetime
import json

users_bp = Blueprint('users', __name__)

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

@users_bp.route('', methods=['GET'])
@jwt_required()
@require_management()
def get_all_users():
    try:
        users = User.query.all()
        return jsonify({
            'users': [user.to_dict() for user in users]
        }), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@users_bp.route('', methods=['POST'])
@jwt_required()
@require_management()
def create_user():
    try:
        current_user_id = get_jwt_identity()
        data = request.get_json()
        
        required_fields = ['username', 'email', 'password', 'first_name', 'last_name', 'role']
        for field in required_fields:
            if not data.get(field):
                return jsonify({'error': f'{field} is required'}), 400
        
        # Check if username or email already exists
        if User.query.filter_by(username=data['username']).first():
            return jsonify({'error': 'Username already exists'}), 400
        
        if User.query.filter_by(email=data['email']).first():
            return jsonify({'error': 'Email already exists'}), 400
        
        # Validate role
        if data['role'] not in ['employee', 'management']:
            return jsonify({'error': 'Role must be either employee or management'}), 400
        
        # Create new user
        user = User(
            username=data['username'],
            email=data['email'],
            first_name=data['first_name'],
            last_name=data['last_name'],
            role=data['role'],
            assigned_location_id=data.get('assigned_location_id')
        )
        user.set_password(data['password'])
        
        db.session.add(user)
        db.session.commit()
        
        # Log the creation
        audit_log = AuditLog(
            user_id=current_user_id,
            action='create_user',
            target_type='user',
            target_id=user.id,
            new_values=json.dumps(user.to_dict()),
            ip_address=request.remote_addr,
            user_agent=request.headers.get('User-Agent')
        )
        db.session.add(audit_log)
        db.session.commit()
        
        return jsonify({
            'message': 'User created successfully',
            'user': user.to_dict()
        }), 201
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@users_bp.route('/<int:user_id>', methods=['GET'])
@jwt_required()
def get_user(user_id):
    try:
        current_user_id = get_jwt_identity()
        claims = get_jwt()
        
        # Users can only view their own profile unless they're management
        if claims.get('role') != 'management' and current_user_id != user_id:
            return jsonify({'error': 'Access denied'}), 403
        
        user = User.query.get(user_id)
        if not user:
            return jsonify({'error': 'User not found'}), 404
        
        return jsonify({'user': user.to_dict()}), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@users_bp.route('/<int:user_id>', methods=['PUT'])
@jwt_required()
@require_management()
def update_user(user_id):
    try:
        current_user_id = get_jwt_identity()
        user = User.query.get(user_id)
        
        if not user:
            return jsonify({'error': 'User not found'}), 404
        
        data = request.get_json()
        old_values = user.to_dict()
        
        # Update allowed fields
        if 'username' in data:
            if data['username'] != user.username:
                if User.query.filter_by(username=data['username']).first():
                    return jsonify({'error': 'Username already exists'}), 400
                user.username = data['username']
        
        if 'email' in data:
            if data['email'] != user.email:
                if User.query.filter_by(email=data['email']).first():
                    return jsonify({'error': 'Email already exists'}), 400
                user.email = data['email']
        
        if 'first_name' in data:
            user.first_name = data['first_name']
        
        if 'last_name' in data:
            user.last_name = data['last_name']
        
        if 'role' in data:
            if data['role'] not in ['employee', 'management']:
                return jsonify({'error': 'Role must be either employee or management'}), 400
            user.role = data['role']
        
        if 'is_active' in data:
            user.is_active = data['is_active']
        
        if 'assigned_location_id' in data:
            user.assigned_location_id = data['assigned_location_id']
        
        db.session.commit()
        
        # Log the update
        audit_log = AuditLog(
            user_id=current_user_id,
            action='update_user',
            target_type='user',
            target_id=user_id,
            old_values=json.dumps(old_values),
            new_values=json.dumps(user.to_dict()),
            ip_address=request.remote_addr,
            user_agent=request.headers.get('User-Agent')
        )
        db.session.add(audit_log)
        db.session.commit()
        
        return jsonify({
            'message': 'User updated successfully',
            'user': user.to_dict()
        }), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@users_bp.route('/<int:user_id>', methods=['DELETE'])
@jwt_required()
@require_management()
def delete_user(user_id):
    try:
        current_user_id = get_jwt_identity()
        user = User.query.get(user_id)
        
        if not user:
            return jsonify({'error': 'User not found'}), 404
        
        # Don't allow deleting yourself
        if user_id == current_user_id:
            return jsonify({'error': 'Cannot delete your own account'}), 400
        
        old_values = user.to_dict()
        
        # Soft delete by deactivating
        user.is_active = False
        db.session.commit()
        
        # Log the deletion
        audit_log = AuditLog(
            user_id=current_user_id,
            action='delete_user',
            target_type='user',
            target_id=user_id,
            old_values=json.dumps(old_values),
            ip_address=request.remote_addr,
            user_agent=request.headers.get('User-Agent')
        )
        db.session.add(audit_log)
        db.session.commit()
        
        return jsonify({'message': 'User deleted successfully'}), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@users_bp.route('/<int:user_id>/assign-location', methods=['PUT'])
@jwt_required()
@require_management()
def assign_location(user_id):
    try:
        current_user_id = get_jwt_identity()
        user = User.query.get(user_id)
        
        if not user:
            return jsonify({'error': 'User not found'}), 404
        
        data = request.get_json()
        location_id = data.get('location_id')
        
        old_values = {'assigned_location_id': user.assigned_location_id}
        user.assigned_location_id = location_id
        db.session.commit()
        
        # Log the assignment
        audit_log = AuditLog(
            user_id=current_user_id,
            action='assign_location',
            target_type='user',
            target_id=user_id,
            old_values=json.dumps(old_values),
            new_values=json.dumps({'assigned_location_id': location_id}),
            ip_address=request.remote_addr,
            user_agent=request.headers.get('User-Agent')
        )
        db.session.add(audit_log)
        db.session.commit()
        
        return jsonify({
            'message': 'Location assigned successfully',
            'user': user.to_dict()
        }), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

