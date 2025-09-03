# WorkTracker - Time & Attendance Management System

A comprehensive work hours tracking website with geolocation features, user authentication, role-based permissions, and mobile-responsive design.

## Features

### 🔐 Authentication & Authorization
- Secure JWT-based authentication
- Role-based access control (Employee/Management)
- Password hashing and security

### 📍 Geolocation Tracking
- GPS-based location verification for clock in/out
- Customizable geofencing radius (20-500 meters)
- Manual entry option when GPS is unavailable
- Location assignment by management

### ⏰ Time Tracking
- Clock in/out functionality with location validation
- Break time tracking (start/end breaks)
- Real-time working hours calculation
- Project/task categorization (optional)

### 📅 Calendar & Scheduling
- Individual employee attendance calendars
- Team calendar for management overview
- Work schedule management with exceptions
- Color-coded attendance status:
  - 🟢 Green: Present (met expected hours)
  - 🟡 Yellow: Partial (worked but less than expected)
  - 🔴 Red: Absent (expected to work but didn't)
  - ⚪ Gray: Not scheduled

### 👥 User Management
- Create and manage employee accounts
- Assign work locations to employees
- Active/inactive user status
- Profile management

### 📋 Request Management
- Employee requests for time edits/write-ins
- Management approval/denial workflow
- Request history and tracking
- Notification system for status updates

### 📊 Reporting & Export
- Timesheet export to spreadsheet format
- Calendar export functionality
- Custom date range selection
- Attendance rate calculations

### 🔔 Notifications
- Real-time notification system
- Request status updates
- System alerts and reminders
- Unread notification counter

### 📱 Mobile-Responsive Design
- Touch-friendly interface
- Responsive layout for all screen sizes
- Mobile-optimized navigation
- Progressive Web App capabilities

### 🔍 Audit Logging
- Complete audit trail of all actions
- User activity tracking
- Change history for all records
- Security and compliance features

## Technology Stack

### Frontend
- **React 19** - Modern UI framework
- **Tailwind CSS** - Utility-first CSS framework
- **Shadcn/ui** - High-quality component library
- **Lucide Icons** - Beautiful icon set
- **React Router** - Client-side routing
- **Vite** - Fast build tool

### Backend
- **Flask** - Python web framework
- **SQLAlchemy** - Database ORM
- **Flask-JWT-Extended** - JWT authentication
- **Flask-CORS** - Cross-origin resource sharing
- **SQLite** - Database (easily upgradeable to PostgreSQL)

### APIs & Services
- **HTML5 Geolocation API** - Location services
- **RESTful API** - Clean API design
- **JSON Web Tokens** - Secure authentication

## Installation & Setup

### Prerequisites
- Python 3.11+
- Node.js 20+
- pnpm (package manager)

### Backend Setup
1. Navigate to the project directory:
   ```bash
   cd work-hours-tracker
   ```

2. Create and activate virtual environment:
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

3. Install Python dependencies:
   ```bash
   pip install -r requirements.txt
   ```

4. Initialize the database:
   ```bash
   python src/main.py
   ```
   This will create the database and default admin user.

### Frontend Setup
1. Navigate to the frontend directory:
   ```bash
   cd src/static
   ```

2. Install dependencies:
   ```bash
   pnpm install
   ```

3. Build for production:
   ```bash
   pnpm run build
   ```

4. Copy built files to Flask static directory:
   ```bash
   cp -r dist/* ./
   ```

### Running the Application
1. Start the Flask backend:
   ```bash
   cd work-hours-tracker
   source venv/bin/activate
   python src/main.py
   ```

2. Access the application at `http://localhost:5000`

## Default Credentials

**Management Account:**
- Username: `admin`
- Password: `admin123`

Use these credentials to access the management dashboard and create employee accounts.

## API Documentation

### Authentication Endpoints
- `POST /api/auth/login` - User login
- `POST /api/auth/logout` - User logout
- `GET /api/auth/me` - Get current user info
- `POST /api/auth/change-password` - Change password

### User Management
- `GET /api/users` - List all users
- `POST /api/users` - Create new user
- `GET /api/users/{id}` - Get user details
- `PUT /api/users/{id}` - Update user
- `DELETE /api/users/{id}` - Delete user

### Location Management
- `GET /api/locations` - List all locations
- `POST /api/locations` - Create new location
- `POST /api/locations/validate` - Validate user location

### Time Tracking
- `POST /api/time/clock-in` - Clock in
- `POST /api/time/clock-out` - Clock out
- `POST /api/time/break-start` - Start break
- `POST /api/time/break-end` - End break
- `GET /api/time/current` - Get current time entry
- `GET /api/time/entries` - Get time entries

### Calendar & Schedules
- `GET /api/calendar/employee/{id}` - Employee calendar
- `GET /api/calendar/team` - Team calendar
- `GET /api/schedules` - Work schedules
- `POST /api/schedules` - Create schedule

### Requests & Notifications
- `GET /api/requests` - List requests
- `POST /api/requests` - Create request
- `PUT /api/requests/{id}/approve` - Approve request
- `GET /api/notifications` - Get notifications

## Configuration

### Environment Variables
- `SECRET_KEY` - Flask secret key for sessions
- `JWT_SECRET_KEY` - JWT signing key
- `DATABASE_URL` - Database connection string (optional)

### Geolocation Settings
- Default radius: 100 meters
- Configurable range: 20-500 meters
- Fallback to manual entry when GPS unavailable

### Security Features
- Password hashing with Werkzeug
- JWT token expiration (8 hours)
- CORS protection
- SQL injection prevention
- XSS protection

## Deployment

### Production Deployment
1. Set environment variables for production
2. Use a production WSGI server (e.g., Gunicorn)
3. Configure reverse proxy (e.g., Nginx)
4. Use PostgreSQL for production database
5. Enable HTTPS for security

### Docker Deployment (Optional)
```dockerfile
FROM python:3.11-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt
COPY . .
EXPOSE 5000
CMD ["python", "src/main.py"]
```

## Usage Guide

### For Management Users
1. **Login** with admin credentials
2. **Create Locations** - Set up work locations with GPS coordinates
3. **Add Employees** - Create employee accounts and assign locations
4. **Set Schedules** - Define work schedules for employees
5. **Monitor Attendance** - View team calendar and attendance reports
6. **Manage Requests** - Approve/deny employee time edit requests

### For Employee Users
1. **Login** with provided credentials
2. **Clock In/Out** - Use location-verified time tracking
3. **Take Breaks** - Track break times during work
4. **View Calendar** - Check personal attendance history
5. **Submit Requests** - Request time edits or corrections
6. **Export Data** - Download personal timesheet reports

## Troubleshooting

### Common Issues
1. **Location not detected**: Enable location services in browser
2. **Login fails**: Check credentials and network connection
3. **Clock in blocked**: Ensure you're within the assigned location radius
4. **Calendar not loading**: Check date range and permissions

### Browser Compatibility
- Chrome 90+
- Firefox 88+
- Safari 14+
- Edge 90+

### Mobile Support
- iOS Safari 14+
- Android Chrome 90+
- Responsive design for all screen sizes

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests if applicable
5. Submit a pull request

## License

This project is licensed under the MIT License - see the LICENSE file for details.

## Support

For support and questions:
- Check the troubleshooting section
- Review the API documentation
- Contact system administrator

## Changelog

### Version 1.0.0
- Initial release with all core features
- Authentication and authorization
- Geolocation tracking
- Calendar and scheduling
- Request management
- Mobile-responsive design
- Audit logging
- Export functionality

