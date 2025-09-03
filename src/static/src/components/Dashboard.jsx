import React, { useState, useEffect } from 'react'
import { 
  Clock, 
  MapPin, 
  Users, 
  Calendar, 
  Settings, 
  Bell, 
  LogOut, 
  Menu,
  X,
  Home,
  FileText,
  BarChart3
} from 'lucide-react'
import { Button } from '@/components/ui/button'
import { Badge } from '@/components/ui/badge'
import { Avatar, AvatarFallback } from '@/components/ui/avatar'
import { notificationsAPI } from '@/lib/api'
import { cn } from '@/lib/utils'

const Dashboard = ({ user, onLogout, children }) => {
  const [sidebarOpen, setSidebarOpen] = useState(false)
  const [unreadCount, setUnreadCount] = useState(0)

  useEffect(() => {
    const fetchUnreadCount = async () => {
      try {
        const response = await notificationsAPI.getUnreadCount()
        setUnreadCount(response.unread_count)
      } catch (error) {
        console.error('Failed to fetch unread count:', error)
      }
    }

    fetchUnreadCount()
    // Poll for updates every 30 seconds
    const interval = setInterval(fetchUnreadCount, 30000)
    return () => clearInterval(interval)
  }, [])

  const navigation = user?.role === 'management' ? [
    { name: 'Dashboard', href: '/', icon: Home, current: true },
    { name: 'Team Calendar', href: '/calendar', icon: Calendar },
    { name: 'Employees', href: '/employees', icon: Users },
    { name: 'Locations', href: '/locations', icon: MapPin },
    { name: 'Requests', href: '/requests', icon: FileText },
    { name: 'Reports', href: '/reports', icon: BarChart3 },
    { name: 'Settings', href: '/settings', icon: Settings },
  ] : [
    { name: 'Dashboard', href: '/', icon: Home, current: true },
    { name: 'Time Tracking', href: '/time', icon: Clock },
    { name: 'My Calendar', href: '/calendar', icon: Calendar },
    { name: 'Requests', href: '/requests', icon: FileText },
    { name: 'Settings', href: '/settings', icon: Settings },
  ]

  const handleLogout = async () => {
    await onLogout()
  }

  return (
    <div className="min-h-screen bg-gray-50">
      {/* Mobile sidebar */}
      <div className={cn(
        'fixed inset-0 z-50 lg:hidden',
        sidebarOpen ? 'block' : 'hidden'
      )}>
        <div className="fixed inset-0 bg-gray-600 bg-opacity-75" onClick={() => setSidebarOpen(false)} />
        <div className="fixed inset-y-0 left-0 flex w-64 flex-col bg-white shadow-xl">
          <div className="flex h-16 items-center justify-between px-4">
            <div className="flex items-center gap-2">
              <div className="p-2 bg-primary rounded-lg">
                <Clock className="h-5 w-5 text-primary-foreground" />
              </div>
              <span className="text-lg font-semibold">WorkTracker</span>
            </div>
            <Button
              variant="ghost"
              size="sm"
              onClick={() => setSidebarOpen(false)}
            >
              <X className="h-5 w-5" />
            </Button>
          </div>
          <nav className="flex-1 px-4 py-4">
            <SidebarNavigation navigation={navigation} />
          </nav>
        </div>
      </div>

      {/* Desktop sidebar */}
      <div className="hidden lg:fixed lg:inset-y-0 lg:flex lg:w-64 lg:flex-col">
        <div className="flex flex-col flex-grow bg-white border-r border-gray-200">
          <div className="flex h-16 items-center px-4">
            <div className="flex items-center gap-2">
              <div className="p-2 bg-primary rounded-lg">
                <Clock className="h-5 w-5 text-primary-foreground" />
              </div>
              <span className="text-lg font-semibold">WorkTracker</span>
            </div>
          </div>
          <nav className="flex-1 px-4 py-4">
            <SidebarNavigation navigation={navigation} />
          </nav>
        </div>
      </div>

      {/* Main content */}
      <div className="lg:pl-64">
        {/* Top bar */}
        <div className="sticky top-0 z-40 flex h-16 shrink-0 items-center gap-x-4 border-b border-gray-200 bg-white px-4 shadow-sm sm:gap-x-6 sm:px-6 lg:px-8">
          <Button
            variant="ghost"
            size="sm"
            className="lg:hidden"
            onClick={() => setSidebarOpen(true)}
          >
            <Menu className="h-5 w-5" />
          </Button>

          <div className="flex flex-1 gap-x-4 self-stretch lg:gap-x-6">
            <div className="flex flex-1 items-center">
              <h1 className="text-lg font-semibold text-gray-900">
                {user?.role === 'management' ? 'Management Dashboard' : 'Employee Dashboard'}
              </h1>
            </div>
            <div className="flex items-center gap-x-4 lg:gap-x-6">
              {/* Notifications */}
              <Button variant="ghost" size="sm" className="relative">
                <Bell className="h-5 w-5" />
                {unreadCount > 0 && (
                  <Badge 
                    variant="destructive" 
                    className="absolute -top-1 -right-1 h-5 w-5 rounded-full p-0 text-xs"
                  >
                    {unreadCount > 99 ? '99+' : unreadCount}
                  </Badge>
                )}
              </Button>

              {/* User menu */}
              <div className="flex items-center gap-x-3">
                <div className="hidden sm:flex sm:flex-col sm:items-end">
                  <p className="text-sm font-medium text-gray-900">
                    {user?.first_name} {user?.last_name}
                  </p>
                  <p className="text-xs text-gray-500 capitalize">
                    {user?.role}
                  </p>
                </div>
                <Avatar className="h-8 w-8">
                  <AvatarFallback>
                    {user?.first_name?.[0]}{user?.last_name?.[0]}
                  </AvatarFallback>
                </Avatar>
                <Button
                  variant="ghost"
                  size="sm"
                  onClick={handleLogout}
                  className="text-gray-500 hover:text-gray-700"
                >
                  <LogOut className="h-4 w-4" />
                </Button>
              </div>
            </div>
          </div>
        </div>

        {/* Page content */}
        <main className="py-6">
          <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
            {children}
          </div>
        </main>
      </div>
    </div>
  )
}

const SidebarNavigation = ({ navigation }) => {
  return (
    <ul className="space-y-1">
      {navigation.map((item) => (
        <li key={item.name}>
          <a
            href={item.href}
            className={cn(
              'group flex gap-x-3 rounded-md p-2 text-sm leading-6 font-semibold transition-colors',
              item.current
                ? 'bg-primary text-primary-foreground'
                : 'text-gray-700 hover:text-primary hover:bg-gray-50'
            )}
          >
            <item.icon
              className={cn(
                'h-5 w-5 shrink-0',
                item.current ? 'text-primary-foreground' : 'text-gray-400 group-hover:text-primary'
              )}
            />
            {item.name}
          </a>
        </li>
      ))}
    </ul>
  )
}

export default Dashboard

