# API Endpoints Structure

## Authentication Endpoints
- `POST /api/auth/login` - User login
- `POST /api/auth/logout` - User logout
- `GET /api/auth/me` - Get current user info
- `POST /api/auth/change-password` - Change password

## User Management Endpoints (Management only)
- `GET /api/users` - Get all users
- `POST /api/users` - Create new user
- `GET /api/users/{id}` - Get user by ID
- `PUT /api/users/{id}` - Update user
- `DELETE /api/users/{id}` - Delete user
- `PUT /api/users/{id}/assign-location` - Assign location to user

## Location Management Endpoints (Management only)
- `GET /api/locations` - Get all locations
- `POST /api/locations` - Create new location
- `GET /api/locations/{id}` - Get location by ID
- `PUT /api/locations/{id}` - Update location
- `DELETE /api/locations/{id}` - Delete location

## Time Tracking Endpoints
- `POST /api/time/clock-in` - Clock in (with geolocation)
- `POST /api/time/clock-out` - Clock out (with geolocation)
- `POST /api/time/break-start` - Start break
- `POST /api/time/break-end` - End break
- `GET /api/time/current` - Get current active time entry
- `GET /api/time/entries` - Get time entries (with date range filter)
- `GET /api/time/entries/{id}` - Get specific time entry
- `PUT /api/time/entries/{id}` - Update time entry (Management only)

## Request Management Endpoints
- `GET /api/requests` - Get requests (filtered by role)
- `POST /api/requests` - Create new request (write-in or edit)
- `GET /api/requests/{id}` - Get specific request
- `PUT /api/requests/{id}/approve` - Approve request (Management only)
- `PUT /api/requests/{id}/deny` - Deny request (Management only)

## Notification Endpoints
- `GET /api/notifications` - Get user notifications
- `PUT /api/notifications/{id}/read` - Mark notification as read
- `PUT /api/notifications/read-all` - Mark all notifications as read

## Export Endpoints
- `GET /api/export/timesheet` - Export timesheet (CSV format)
- `GET /api/export/calendar` - Export calendar data (JSON format)

## Audit Log Endpoints (Management only)
- `GET /api/audit-logs` - Get audit logs with filters

## Utility Endpoints
- `POST /api/utils/validate-location` - Validate if user is within allowed location
- `GET /api/utils/locations/nearby` - Get nearby locations for user

