from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity, get_jwt
from src.models.user import db, Location, AuditLog
import json
import math

locations_bp = Blueprint('locations', __name__)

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

@locations_bp.route('', methods=['GET'])
@jwt_required()
def get_all_locations():
    try:
        claims = get_jwt()
        
        if claims.get('role') == 'management':
            # Management can see all locations
            locations = Location.query.filter_by(is_active=True).all()
        else:
            # Employees can only see active locations
            locations = Location.query.filter_by(is_active=True).all()
        
        return jsonify({
            'locations': [location.to_dict() for location in locations]
        }), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@locations_bp.route('', methods=['POST'])
@jwt_required()
@require_management()
def create_location():
    try:
        current_user_id = get_jwt_identity()
        data = request.get_json()
        
        required_fields = ['name', 'address', 'latitude', 'longitude']
        for field in required_fields:
            if field not in data:
                return jsonify({'error': f'{field} is required'}), 400
        
        # Validate radius
        radius = data.get('radius_meters', 50)
        if radius < 20 or radius > 500:
            return jsonify({'error': 'Radius must be between 20 and 500 meters'}), 400
        
        # Validate coordinates
        try:
            latitude = float(data['latitude'])
            longitude = float(data['longitude'])
            
            if not (-90 <= latitude <= 90):
                return jsonify({'error': 'Latitude must be between -90 and 90'}), 400
            
            if not (-180 <= longitude <= 180):
                return jsonify({'error': 'Longitude must be between -180 and 180'}), 400
                
        except (ValueError, TypeError):
            return jsonify({'error': 'Invalid latitude or longitude format'}), 400
        
        # Create new location
        location = Location(
            name=data['name'],
            address=data['address'],
            latitude=latitude,
            longitude=longitude,
            radius_meters=radius,
            created_by=current_user_id
        )
        
        db.session.add(location)
        db.session.commit()
        
        # Log the creation
        audit_log = AuditLog(
            user_id=current_user_id,
            action='create_location',
            target_type='location',
            target_id=location.id,
            new_values=json.dumps(location.to_dict()),
            ip_address=request.remote_addr,
            user_agent=request.headers.get('User-Agent')
        )
        db.session.add(audit_log)
        db.session.commit()
        
        return jsonify({
            'message': 'Location created successfully',
            'location': location.to_dict()
        }), 201
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@locations_bp.route('/<int:location_id>', methods=['GET'])
@jwt_required()
def get_location(location_id):
    try:
        location = Location.query.get(location_id)
        
        if not location:
            return jsonify({'error': 'Location not found'}), 404
        
        return jsonify({'location': location.to_dict()}), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@locations_bp.route('/<int:location_id>', methods=['PUT'])
@jwt_required()
@require_management()
def update_location(location_id):
    try:
        current_user_id = get_jwt_identity()
        location = Location.query.get(location_id)
        
        if not location:
            return jsonify({'error': 'Location not found'}), 404
        
        data = request.get_json()
        old_values = location.to_dict()
        
        # Update allowed fields
        if 'name' in data:
            location.name = data['name']
        
        if 'address' in data:
            location.address = data['address']
        
        if 'latitude' in data:
            try:
                latitude = float(data['latitude'])
                if not (-90 <= latitude <= 90):
                    return jsonify({'error': 'Latitude must be between -90 and 90'}), 400
                location.latitude = latitude
            except (ValueError, TypeError):
                return jsonify({'error': 'Invalid latitude format'}), 400
        
        if 'longitude' in data:
            try:
                longitude = float(data['longitude'])
                if not (-180 <= longitude <= 180):
                    return jsonify({'error': 'Longitude must be between -180 and 180'}), 400
                location.longitude = longitude
            except (ValueError, TypeError):
                return jsonify({'error': 'Invalid longitude format'}), 400
        
        if 'radius_meters' in data:
            radius = data['radius_meters']
            if radius < 20 or radius > 500:
                return jsonify({'error': 'Radius must be between 20 and 500 meters'}), 400
            location.radius_meters = radius
        
        if 'is_active' in data:
            location.is_active = data['is_active']
        
        db.session.commit()
        
        # Log the update
        audit_log = AuditLog(
            user_id=current_user_id,
            action='update_location',
            target_type='location',
            target_id=location_id,
            old_values=json.dumps(old_values),
            new_values=json.dumps(location.to_dict()),
            ip_address=request.remote_addr,
            user_agent=request.headers.get('User-Agent')
        )
        db.session.add(audit_log)
        db.session.commit()
        
        return jsonify({
            'message': 'Location updated successfully',
            'location': location.to_dict()
        }), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@locations_bp.route('/<int:location_id>', methods=['DELETE'])
@jwt_required()
@require_management()
def delete_location(location_id):
    try:
        current_user_id = get_jwt_identity()
        location = Location.query.get(location_id)
        
        if not location:
            return jsonify({'error': 'Location not found'}), 404
        
        old_values = location.to_dict()
        
        # Soft delete by deactivating
        location.is_active = False
        db.session.commit()
        
        # Log the deletion
        audit_log = AuditLog(
            user_id=current_user_id,
            action='delete_location',
            target_type='location',
            target_id=location_id,
            old_values=json.dumps(old_values),
            ip_address=request.remote_addr,
            user_agent=request.headers.get('User-Agent')
        )
        db.session.add(audit_log)
        db.session.commit()
        
        return jsonify({'message': 'Location deleted successfully'}), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@locations_bp.route('/validate', methods=['POST'])
@jwt_required()
def validate_location():
    try:
        data = request.get_json()
        user_latitude = data.get('latitude')
        user_longitude = data.get('longitude')
        location_id = data.get('location_id')
        
        if not all([user_latitude, user_longitude, location_id]):
            return jsonify({'error': 'Latitude, longitude, and location_id are required'}), 400
        
        location = Location.query.get(location_id)
        if not location or not location.is_active:
            return jsonify({'error': 'Location not found or inactive'}), 404
        
        # Calculate distance
        distance = calculate_distance(
            user_latitude, user_longitude,
            location.latitude, location.longitude
        )
        
        is_within_range = distance <= location.radius_meters
        
        return jsonify({
            'is_within_range': is_within_range,
            'distance_meters': round(distance, 2),
            'allowed_radius': location.radius_meters,
            'location': location.to_dict()
        }), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@locations_bp.route('/nearby', methods=['POST'])
@jwt_required()
def get_nearby_locations():
    try:
        data = request.get_json()
        user_latitude = data.get('latitude')
        user_longitude = data.get('longitude')
        max_distance = data.get('max_distance', 1000)  # Default 1km
        
        if not all([user_latitude, user_longitude]):
            return jsonify({'error': 'Latitude and longitude are required'}), 400
        
        locations = Location.query.filter_by(is_active=True).all()
        nearby_locations = []
        
        for location in locations:
            distance = calculate_distance(
                user_latitude, user_longitude,
                location.latitude, location.longitude
            )
            
            if distance <= max_distance:
                location_dict = location.to_dict()
                location_dict['distance_meters'] = round(distance, 2)
                location_dict['is_within_range'] = distance <= location.radius_meters
                nearby_locations.append(location_dict)
        
        # Sort by distance
        nearby_locations.sort(key=lambda x: x['distance_meters'])
        
        return jsonify({
            'nearby_locations': nearby_locations,
            'user_location': {
                'latitude': user_latitude,
                'longitude': user_longitude
            }
        }), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

