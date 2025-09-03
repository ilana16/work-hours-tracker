import React, { useState, useEffect } from 'react';
import { BrowserRouter as Router, Routes, Route, Navigate } from 'react-router-dom';
import { authAPI, utils } from '@/lib/api';
import LoginForm from '@/components/LoginForm';
import Dashboard from '@/components/Dashboard';
import EmployeeDashboard from '@/components/dashboards/EmployeeDashboard';
import ManagementDashboard from '@/components/dashboards/ManagementDashboard';
import NotFound from '@/components/NotFound';
import './App.css'

const App = () => {
  const [user, setUser] = useState(null);
  const [isLoading, setIsLoading] = useState(true);

  useEffect(() => {
    const checkUser = async () => {
      if (utils.isAuthenticated()) {
        try {
          const response = await authAPI.getCurrentUser();
          setUser(response.user);
        } catch (error) {
          console.error('Failed to fetch user:', error);
          handleLogout();
        }
      }
      setIsLoading(false);
    };

    checkUser();
  }, []);

  const handleLoginSuccess = (loggedInUser) => {
    setUser(loggedInUser);
  };

  const handleLogout = async () => {
    try {
      await authAPI.logout();
    } catch (error) {
      console.error('Logout failed:', error);
    } finally {
      setUser(null);
    }
  };

  if (isLoading) {
    return (
      <div className="min-h-screen flex items-center justify-center">
        <div className="w-8 h-8 border-4 border-primary border-t-transparent rounded-full animate-spin"></div>
      </div>
    );
  }

  return (
    <Router>
      <div className="min-h-screen bg-background text-foreground">
        <Routes>
          <Route 
            path="/login" 
            element={user ? <Navigate to="/" /> : <LoginForm onLoginSuccess={handleLoginSuccess} />} 
          />
          <Route 
            path="/*" 
            element={user ? <DashboardLayout user={user} onLogout={handleLogout} /> : <Navigate to="/login" />} 
          />
        </Routes>
      </div>
    </Router>
  );
};

const DashboardLayout = ({ user, onLogout }) => {
  return (
    <Dashboard user={user} onLogout={onLogout}>
      <Routes>
        <Route 
          path="/" 
          element={user.role === 'management' ? <ManagementDashboard /> : <EmployeeDashboard user={user} />} 
        />
        {/* Add more specific routes for management and employee dashboards here */}
        <Route path="*" element={<NotFound />} />
      </Routes>
    </Dashboard>
  );
};

export default App;
