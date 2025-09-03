import React, { useState, useEffect } from 'react'
import { ChevronLeft, ChevronRight, Calendar as CalendarIcon } from 'lucide-react'
import { cn } from '@/lib/utils'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Badge } from '@/components/ui/badge'

const AttendanceCalendar = ({ 
  calendarData = [], 
  onDateClick, 
  title = "Attendance Calendar",
  showLegend = true,
  className 
}) => {
  const [currentDate, setCurrentDate] = useState(new Date())
  const [viewMode, setViewMode] = useState('month') // 'month' or 'week'

  // Get the first day of the current month
  const firstDayOfMonth = new Date(currentDate.getFullYear(), currentDate.getMonth(), 1)
  const lastDayOfMonth = new Date(currentDate.getFullYear(), currentDate.getMonth() + 1, 0)
  
  // Get the first day of the calendar view (might be from previous month)
  const firstDayOfCalendar = new Date(firstDayOfMonth)
  firstDayOfCalendar.setDate(firstDayOfCalendar.getDate() - firstDayOfMonth.getDay() + 1) // Start from Monday

  // Generate calendar days
  const generateCalendarDays = () => {
    const days = []
    const currentDay = new Date(firstDayOfCalendar)
    
    // Generate 6 weeks (42 days) to ensure full month coverage
    for (let i = 0; i < 42; i++) {
      const dayData = calendarData.find(data => 
        data.date === currentDay.toISOString().split('T')[0]
      )
      
      days.push({
        date: new Date(currentDay),
        dayNumber: currentDay.getDate(),
        isCurrentMonth: currentDay.getMonth() === currentDate.getMonth(),
        isToday: currentDay.toDateString() === new Date().toDateString(),
        data: dayData
      })
      
      currentDay.setDate(currentDay.getDate() + 1)
    }
    
    return days
  }

  const calendarDays = generateCalendarDays()

  const navigateMonth = (direction) => {
    const newDate = new Date(currentDate)
    newDate.setMonth(newDate.getMonth() + direction)
    setCurrentDate(newDate)
  }

  const getStatusColor = (status) => {
    switch (status) {
      case 'present':
        return 'bg-green-100 text-green-800 border-green-200 hover:bg-green-200'
      case 'partial':
        return 'bg-yellow-100 text-yellow-800 border-yellow-200 hover:bg-yellow-200'
      case 'absent':
        return 'bg-red-100 text-red-800 border-red-200 hover:bg-red-200'
      case 'not_scheduled':
        return 'bg-gray-100 text-gray-600 border-gray-200 hover:bg-gray-200'
      default:
        return 'bg-background hover:bg-accent hover:text-accent-foreground border-border'
    }
  }

  const getStatusIcon = (status) => {
    switch (status) {
      case 'present':
        return '✓'
      case 'partial':
        return '⚠'
      case 'absent':
        return '✗'
      case 'not_scheduled':
        return '—'
      default:
        return ''
    }
  }

  const formatMonthYear = (date) => {
    return date.toLocaleDateString('en-US', { month: 'long', year: 'numeric' })
  }

  return (
    <Card className={cn('w-full', className)}>
      <CardHeader>
        <div className="flex items-center justify-between">
          <CardTitle className="flex items-center gap-2">
            <CalendarIcon className="h-5 w-5" />
            {title}
          </CardTitle>
          <div className="flex items-center gap-2">
            <Button
              variant="outline"
              size="sm"
              onClick={() => navigateMonth(-1)}
            >
              <ChevronLeft className="h-4 w-4" />
            </Button>
            <div className="text-sm font-medium min-w-[140px] text-center">
              {formatMonthYear(currentDate)}
            </div>
            <Button
              variant="outline"
              size="sm"
              onClick={() => navigateMonth(1)}
            >
              <ChevronRight className="h-4 w-4" />
            </Button>
          </div>
        </div>
      </CardHeader>
      <CardContent>
        <div className="space-y-4">
          {/* Calendar Grid */}
          <div className="grid grid-cols-7 gap-1">
            {/* Day headers */}
            {['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'].map((day) => (
              <div
                key={day}
                className="p-2 text-center text-sm font-medium text-muted-foreground"
              >
                {day}
              </div>
            ))}
            
            {/* Calendar days */}
            {calendarDays.map((day, index) => (
              <button
                key={index}
                className={cn(
                  'relative p-2 text-sm border rounded-md transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2',
                  !day.isCurrentMonth && 'opacity-30',
                  day.isToday && 'ring-2 ring-primary',
                  day.data?.status ? getStatusColor(day.data.status) : 'bg-background hover:bg-accent hover:text-accent-foreground border-border'
                )}
                onClick={() => onDateClick && onDateClick(day.date, day.data)}
              >
                <div className="flex flex-col items-center justify-center min-h-[40px]">
                  <span className={cn(
                    'text-xs',
                    day.isToday && 'font-bold'
                  )}>
                    {day.dayNumber}
                  </span>
                  {day.data?.status && (
                    <span className="text-xs mt-1">
                      {getStatusIcon(day.data.status)}
                    </span>
                  )}
                  {day.data?.actual_hours > 0 && (
                    <span className="text-xs text-muted-foreground">
                      {day.data.actual_hours.toFixed(1)}h
                    </span>
                  )}
                </div>
              </button>
            ))}
          </div>

          {/* Legend */}
          {showLegend && (
            <div className="flex flex-wrap gap-2 pt-4 border-t">
              <div className="flex items-center gap-1">
                <div className="w-3 h-3 rounded bg-green-100 border border-green-200"></div>
                <span className="text-xs text-muted-foreground">Present</span>
              </div>
              <div className="flex items-center gap-1">
                <div className="w-3 h-3 rounded bg-yellow-100 border border-yellow-200"></div>
                <span className="text-xs text-muted-foreground">Partial</span>
              </div>
              <div className="flex items-center gap-1">
                <div className="w-3 h-3 rounded bg-red-100 border border-red-200"></div>
                <span className="text-xs text-muted-foreground">Absent</span>
              </div>
              <div className="flex items-center gap-1">
                <div className="w-3 h-3 rounded bg-gray-100 border border-gray-200"></div>
                <span className="text-xs text-muted-foreground">Not Scheduled</span>
              </div>
            </div>
          )}
        </div>
      </CardContent>
    </Card>
  )
}

export default AttendanceCalendar

