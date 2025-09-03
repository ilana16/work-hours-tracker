import React, { useState, useEffect } from 'react'
import { 
  Clock, 
  MapPin, 
  Calendar, 
  Play, 
  Square, 
  Coffee,
  AlertCircle,
  CheckCircle,
  Timer
} from 'lucide-react'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Badge } from '@/components/ui/badge'
import { Alert, AlertDescription } from '@/components/ui/alert'
import { timeAPI, locationsAPI, calendarAPI } from '@/lib/api'
import { getCurrentPosition, isWithinRadius, formatDistance } from '@/lib/geolocation'
import AttendanceCalendar from '@/components/AttendanceCalendar'

const EmployeeDashboard = ({ user }) => {
  const [currentEntry, setCurrentEntry] = useState(null)
  const [location, setLocation] = useState(null)
  const [locationStatus, setLocationStatus] = useState('checking')
  const [isLoading, setIsLoading] = useState(false)
  const [error, setError] = useState('')
  const [calendarData, setCalendarData] = useState([])
  const [workingTime, setWorkingTime] = useState(0)

  useEffect(() => {
    fetchCurrentEntry()
    fetchCalendarData()
  }, [])

  useEffect(() => {
    let interval
    if (currentEntry && !currentEntry.clock_out_time) {
      interval = setInterval(() => {
        const startTime = new Date(currentEntry.clock_in_time)
        const now = new Date()
        const diffMs = now - startTime
        const diffHours = diffMs / (1000 * 60 * 60)
        setWorkingTime(diffHours)
      }, 1000)
    }
    return () => clearInterval(interval)
  }, [currentEntry])

  const fetchCurrentEntry = async () => {
    try {
      const response = await timeAPI.getCurrentEntry()
      setCurrentEntry(response.active_entry)
    } catch (error) {
      console.error('Failed to fetch current entry:', error)
    }
  }

  const fetchCalendarData = async () => {
    try {
      const now = new Date()
      const startDate = new Date(now.getFullYear(), now.getMonth(), 1).toISOString().split('T')[0]
      const endDate = new Date(now.getFullYear(), now.getMonth() + 1, 0).toISOString().split('T')[0]
      
      const response = await calendarAPI.getEmployeeCalendar(user.id, startDate, endDate)
      setCalendarData(response.calendar_data)
    } catch (error) {
      console.error('Failed to fetch calendar data:', error)
    }
  }

  const checkLocation = async () => {
    setLocationStatus('checking')
    try {
      const position = await getCurrentPosition()
      setLocation(position)

      if (user.assigned_location_id) {
        const response = await locationsAPI.validate(
          position.latitude,
          position.longitude,
          user.assigned_location_id
        )
        
        if (response.is_within_range) {
          setLocationStatus('valid')
        } else {
          setLocationStatus('invalid')
          setError(`You are ${formatDistance(response.distance_meters)} away from your assigned location. You need to be within ${response.allowed_radius}m.`)
        }
      } else {
        setLocationStatus('no_location')
        setError('No location assigned to your account. Please contact management.')
      }
    } catch (error) {
      setLocationStatus('error')
      setError(error.message)
    }
  }

  const handleClockIn = async () => {
    setIsLoading(true)
    setError('')

    try {
      if (locationStatus !== 'valid') {
        await checkLocation()
        if (locationStatus !== 'valid') {
          return
        }
      }

      await timeAPI.clockIn(
        location.latitude,
        location.longitude,
        false, // not manual entry
        '', // project task
        '' // notes
      )

      await fetchCurrentEntry()
    } catch (error) {
      setError(error.message)
    } finally {
      setIsLoading(false)
    }
  }

  const handleClockOut = async () => {
    setIsLoading(true)
    setError('')

    try {
      if (locationStatus !== 'valid') {
        await checkLocation()
        if (locationStatus !== 'valid') {
          return
        }
      }

      await timeAPI.clockOut(
        location.latitude,
        location.longitude,
        false, // not manual entry
        '' // notes
      )

      await fetchCurrentEntry()
      setWorkingTime(0)
    } catch (error) {
      setError(error.message)
    } finally {
      setIsLoading(false)
    }
  }

  const handleStartBreak = async () => {
    setIsLoading(true)
    try {
      await timeAPI.startBreak()
      await fetchCurrentEntry()
    } catch (error) {
      setError(error.message)
    } finally {
      setIsLoading(false)
    }
  }

  const handleEndBreak = async () => {
    setIsLoading(true)
    try {
      await timeAPI.endBreak()
      await fetchCurrentEntry()
    } catch (error) {
      setError(error.message)
    } finally {
      setIsLoading(false)
    }
  }

  const formatTime = (hours) => {
    const h = Math.floor(hours)
    const m = Math.floor((hours - h) * 60)
    return `${h}h ${m}m`
  }

  const isOnBreak = currentEntry?.break_start_time && !currentEntry?.break_end_time
  const isClockedIn = currentEntry && !currentEntry.clock_out_time

  return (
    <div className="space-y-6">
      {/* Welcome Header */}
      <div>
        <h1 className="text-2xl font-bold text-gray-900">
          Welcome back, {user.first_name}!
        </h1>
        <p className="text-gray-600">
          {new Date().toLocaleDateString('en-US', { 
            weekday: 'long', 
            year: 'numeric', 
            month: 'long', 
            day: 'numeric' 
          })}
        </p>
      </div>

      {/* Error Alert */}
      {error && (
        <Alert variant="destructive">
          <AlertCircle className="h-4 w-4" />
          <AlertDescription>{error}</AlertDescription>
        </Alert>
      )}

      {/* Time Tracking Card */}
      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <Clock className="h-5 w-5" />
            Time Tracking
          </CardTitle>
          <CardDescription>
            Clock in and out, manage your work hours
          </CardDescription>
        </CardHeader>
        <CardContent className="space-y-4">
          {/* Current Status */}
          <div className="flex items-center justify-between p-4 bg-gray-50 rounded-lg">
            <div>
              <p className="text-sm text-gray-600">Current Status</p>
              <p className="font-semibold">
                {isClockedIn ? (
                  isOnBreak ? (
                    <span className="text-yellow-600">On Break</span>
                  ) : (
                    <span className="text-green-600">Working</span>
                  )
                ) : (
                  <span className="text-gray-600">Not Clocked In</span>
                )}
              </p>
            </div>
            {isClockedIn && (
              <div className="text-right">
                <p className="text-sm text-gray-600">Working Time</p>
                <p className="font-semibold text-lg">
                  {formatTime(workingTime)}
                </p>
              </div>
            )}
          </div>

          {/* Location Status */}
          <div className="flex items-center gap-2 p-3 bg-blue-50 rounded-lg">
            <MapPin className="h-4 w-4 text-blue-600" />
            <div className="flex-1">
              <p className="text-sm font-medium text-blue-900">Location Status</p>
              <p className="text-xs text-blue-700">
                {locationStatus === 'checking' && 'Checking location...'}
                {locationStatus === 'valid' && 'Within allowed location'}
                {locationStatus === 'invalid' && 'Outside allowed location'}
                {locationStatus === 'error' && 'Location unavailable'}
                {locationStatus === 'no_location' && 'No location assigned'}
              </p>
            </div>
            <Button
              variant="outline"
              size="sm"
              onClick={checkLocation}
              disabled={isLoading}
            >
              Check Location
            </Button>
          </div>

          {/* Action Buttons */}
          <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
            {!isClockedIn ? (
              <Button
                onClick={handleClockIn}
                disabled={isLoading || locationStatus !== 'valid'}
                className="flex items-center gap-2"
                size="lg"
              >
                <Play className="h-4 w-4" />
                Clock In
              </Button>
            ) : (
              <>
                <Button
                  onClick={handleClockOut}
                  disabled={isLoading || locationStatus !== 'valid'}
                  variant="destructive"
                  className="flex items-center gap-2"
                  size="lg"
                >
                  <Square className="h-4 w-4" />
                  Clock Out
                </Button>
                
                {!isOnBreak ? (
                  <Button
                    onClick={handleStartBreak}
                    disabled={isLoading}
                    variant="outline"
                    className="flex items-center gap-2"
                    size="lg"
                  >
                    <Coffee className="h-4 w-4" />
                    Start Break
                  </Button>
                ) : (
                  <Button
                    onClick={handleEndBreak}
                    disabled={isLoading}
                    className="flex items-center gap-2"
                    size="lg"
                  >
                    <Timer className="h-4 w-4" />
                    End Break
                  </Button>
                )}
              </>
            )}
          </div>

          {/* Current Entry Details */}
          {currentEntry && (
            <div className="p-4 border rounded-lg space-y-2">
              <h4 className="font-medium">Current Session</h4>
              <div className="grid grid-cols-2 gap-4 text-sm">
                <div>
                  <p className="text-gray-600">Clock In</p>
                  <p className="font-medium">
                    {new Date(currentEntry.clock_in_time).toLocaleTimeString()}
                  </p>
                </div>
                {currentEntry.clock_out_time && (
                  <div>
                    <p className="text-gray-600">Clock Out</p>
                    <p className="font-medium">
                      {new Date(currentEntry.clock_out_time).toLocaleTimeString()}
                    </p>
                  </div>
                )}
                {currentEntry.total_break_minutes > 0 && (
                  <div>
                    <p className="text-gray-600">Break Time</p>
                    <p className="font-medium">
                      {currentEntry.total_break_minutes} minutes
                    </p>
                  </div>
                )}
              </div>
            </div>
          )}
        </CardContent>
      </Card>

      {/* Calendar Card */}
      <AttendanceCalendar
        calendarData={calendarData}
        title="My Attendance Calendar"
        onDateClick={(date, data) => {
          console.log('Date clicked:', date, data)
        }}
      />
    </div>
  )
}

export default EmployeeDashboard

