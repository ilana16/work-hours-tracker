import React, { useState, useEffect } from 'react'
import { 
  Users, 
  Calendar, 
  Clock, 
  MapPin, 
  FileText, 
  TrendingUp,
  AlertCircle,
  CheckCircle,
  XCircle,
  Minus
} from 'lucide-react'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Badge } from '@/components/ui/badge'
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs'
import { usersAPI, calendarAPI, requestsAPI, timeAPI } from '@/lib/api'
import AttendanceCalendar from '@/components/AttendanceCalendar'

const ManagementDashboard = () => {
  const [stats, setStats] = useState({
    totalEmployees: 0,
    activeEmployees: 0,
    pendingRequests: 0,
    todayAttendance: { present: 0, absent: 0, partial: 0 }
  })
  const [teamCalendar, setTeamCalendar] = useState([])
  const [recentRequests, setRecentRequests] = useState([])
  const [isLoading, setIsLoading] = useState(true)

  useEffect(() => {
    fetchDashboardData()
  }, [])

  const fetchDashboardData = async () => {
    setIsLoading(true)
    try {
      await Promise.all([
        fetchStats(),
        fetchTeamCalendar(),
        fetchRecentRequests()
      ])
    } catch (error) {
      console.error('Failed to fetch dashboard data:', error)
    } finally {
      setIsLoading(false)
    }
  }

  const fetchStats = async () => {
    try {
      const usersResponse = await usersAPI.getAll()
      const employees = usersResponse.users.filter(user => user.role === 'employee')
      const activeEmployees = employees.filter(user => user.is_active)

      const requestsResponse = await requestsAPI.getAll({ status: 'pending' })
      
      // Get today's attendance
      const today = new Date().toISOString().split('T')[0]
      const calendarResponse = await calendarAPI.getTeamCalendar(today, today)
      
      let todayAttendance = { present: 0, absent: 0, partial: 0, not_scheduled: 0 }
      calendarResponse.team_calendar.forEach(employee => {
        const todayData = employee.calendar_data.find(day => day.date === today)
        if (todayData) {
          todayAttendance[todayData.status] = (todayAttendance[todayData.status] || 0) + 1
        }
      })

      setStats({
        totalEmployees: employees.length,
        activeEmployees: activeEmployees.length,
        pendingRequests: requestsResponse.requests.length,
        todayAttendance
      })
    } catch (error) {
      console.error('Failed to fetch stats:', error)
    }
  }

  const fetchTeamCalendar = async () => {
    try {
      const now = new Date()
      const startDate = new Date(now.getFullYear(), now.getMonth(), 1).toISOString().split('T')[0]
      const endDate = new Date(now.getFullYear(), now.getMonth() + 1, 0).toISOString().split('T')[0]
      
      const response = await calendarAPI.getTeamCalendar(startDate, endDate)
      
      // Transform team calendar data for the calendar component
      const calendarData = []
      const dateMap = new Map()

      response.team_calendar.forEach(employee => {
        employee.calendar_data.forEach(day => {
          if (!dateMap.has(day.date)) {
            dateMap.set(day.date, {
              date: day.date,
              employees: [],
              summary: { present: 0, absent: 0, partial: 0, not_scheduled: 0 }
            })
          }
          
          const dayData = dateMap.get(day.date)
          dayData.employees.push({
            name: `${employee.employee.first_name} ${employee.employee.last_name}`,
            status: day.status,
            hours: day.actual_hours
          })
          dayData.summary[day.status]++
        })
      })

      // Convert map to array and determine overall status for each day
      dateMap.forEach((dayData, date) => {
        const { present, absent, partial } = dayData.summary
        let overallStatus = 'not_scheduled'
        
        if (present > 0 && absent === 0 && partial === 0) {
          overallStatus = 'present'
        } else if (absent > 0 || partial > 0) {
          overallStatus = present > absent + partial ? 'partial' : 'absent'
        }
        
        calendarData.push({
          ...dayData,
          status: overallStatus,
          actual_hours: dayData.employees.reduce((sum, emp) => sum + emp.hours, 0)
        })
      })

      setTeamCalendar(calendarData)
    } catch (error) {
      console.error('Failed to fetch team calendar:', error)
    }
  }

  const fetchRecentRequests = async () => {
    try {
      const response = await requestsAPI.getAll({ 
        status: 'pending',
        per_page: 5 
      })
      setRecentRequests(response.requests)
    } catch (error) {
      console.error('Failed to fetch recent requests:', error)
    }
  }

  const getStatusIcon = (status) => {
    switch (status) {
      case 'present':
        return <CheckCircle className="h-4 w-4 text-green-600" />
      case 'absent':
        return <XCircle className="h-4 w-4 text-red-600" />
      case 'partial':
        return <AlertCircle className="h-4 w-4 text-yellow-600" />
      default:
        return <Minus className="h-4 w-4 text-gray-400" />
    }
  }

  const getStatusColor = (status) => {
    switch (status) {
      case 'present':
        return 'text-green-600 bg-green-50'
      case 'absent':
        return 'text-red-600 bg-red-50'
      case 'partial':
        return 'text-yellow-600 bg-yellow-50'
      default:
        return 'text-gray-600 bg-gray-50'
    }
  }

  if (isLoading) {
    return (
      <div className="flex items-center justify-center min-h-[400px]">
        <div className="w-8 h-8 border-4 border-primary border-t-transparent rounded-full animate-spin"></div>
      </div>
    )
  }

  return (
    <div className="space-y-6">
      {/* Welcome Header */}
      <div>
        <h1 className="text-2xl font-bold text-gray-900">Management Dashboard</h1>
        <p className="text-gray-600">
          Overview of team attendance and performance
        </p>
      </div>

      {/* Stats Cards */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">Total Employees</CardTitle>
            <Users className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">{stats.totalEmployees}</div>
            <p className="text-xs text-muted-foreground">
              {stats.activeEmployees} active
            </p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">Today's Attendance</CardTitle>
            <Calendar className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold text-green-600">
              {stats.todayAttendance.present}
            </div>
            <p className="text-xs text-muted-foreground">
              {stats.todayAttendance.absent} absent, {stats.todayAttendance.partial} partial
            </p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">Pending Requests</CardTitle>
            <FileText className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold text-orange-600">
              {stats.pendingRequests}
            </div>
            <p className="text-xs text-muted-foreground">
              Require your attention
            </p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">Attendance Rate</CardTitle>
            <TrendingUp className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold text-blue-600">
              {stats.totalEmployees > 0 
                ? Math.round((stats.todayAttendance.present / stats.totalEmployees) * 100)
                : 0}%
            </div>
            <p className="text-xs text-muted-foreground">
              Today's rate
            </p>
          </CardContent>
        </Card>
      </div>

      {/* Main Content Tabs */}
      <Tabs defaultValue="calendar" className="space-y-4">
        <TabsList>
          <TabsTrigger value="calendar">Team Calendar</TabsTrigger>
          <TabsTrigger value="requests">Recent Requests</TabsTrigger>
        </TabsList>

        <TabsContent value="calendar" className="space-y-4">
          <AttendanceCalendar
            calendarData={teamCalendar}
            title="Team Attendance Calendar"
            onDateClick={(date, data) => {
              console.log('Team calendar date clicked:', date, data)
            }}
          />
        </TabsContent>

        <TabsContent value="requests" className="space-y-4">
          <Card>
            <CardHeader>
              <CardTitle>Recent Requests</CardTitle>
              <CardDescription>
                Pending requests that need your attention
              </CardDescription>
            </CardHeader>
            <CardContent>
              {recentRequests.length === 0 ? (
                <div className="text-center py-8 text-gray-500">
                  <FileText className="h-12 w-12 mx-auto mb-4 text-gray-300" />
                  <p>No pending requests</p>
                </div>
              ) : (
                <div className="space-y-4">
                  {recentRequests.map((request) => (
                    <div
                      key={request.id}
                      className="flex items-center justify-between p-4 border rounded-lg"
                    >
                      <div className="flex-1">
                        <div className="flex items-center gap-2 mb-1">
                          <p className="font-medium">
                            {request.user?.first_name} {request.user?.last_name}
                          </p>
                          <Badge variant="outline" className="capitalize">
                            {request.request_type.replace('_', ' ')}
                          </Badge>
                        </div>
                        <p className="text-sm text-gray-600 mb-2">
                          {request.reason}
                        </p>
                        <p className="text-xs text-gray-500">
                          {new Date(request.created_at).toLocaleDateString()}
                        </p>
                      </div>
                      <div className="flex gap-2">
                        <Button size="sm" variant="outline">
                          Review
                        </Button>
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </CardContent>
          </Card>
        </TabsContent>
      </Tabs>
    </div>
  )
}

export default ManagementDashboard

