import { createContext, useCallback, useContext, useEffect, useState } from 'react';
import { authApi, extractApiError } from '../api/client';

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [token, setToken] = useState(() => localStorage.getItem('shieldstack_token'));
  const [user, setUser] = useState(() => {
    try {
      const saved = localStorage.getItem('shieldstack_user');
      return saved ? JSON.parse(saved) : null;
    } catch {
      return null;
    }
  });
  const [loading, setLoading] = useState(() => Boolean(localStorage.getItem('shieldstack_token')));

  const clearSession = useCallback(() => {
    localStorage.removeItem('shieldstack_token');
    localStorage.removeItem('shieldstack_user');
    setToken(null);
    setUser(null);
  }, []);

  const persistSession = useCallback((accessToken, userData) => {
    localStorage.setItem('shieldstack_token', accessToken);
    localStorage.setItem('shieldstack_user', JSON.stringify(userData));
    setToken(accessToken);
    setUser(userData);
  }, []);

  useEffect(() => {
    const handleUnauthorized = () => {
      clearSession();
    };
    window.addEventListener('shieldstack:unauthorized', handleUnauthorized);
    return () => window.removeEventListener('shieldstack:unauthorized', handleUnauthorized);
  }, [clearSession]);

  useEffect(() => {
    let active = true;
    async function verifySession() {
      if (!token) {
        setLoading(false);
        return;
      }
      try {
        const me = await authApi.me();
        if (active) {
          setUser(me);
          localStorage.setItem('shieldstack_user', JSON.stringify(me));
        }
      } catch {
        if (active) {
          clearSession();
        }
      } finally {
        if (active) {
          setLoading(false);
        }
      }
    }
    verifySession();
    return () => {
      active = false;
    };
  }, [token, clearSession]);

  const login = async (credentials) => {
    const data = await authApi.login(credentials);
    const accessToken = data.access_token;
    let userData = data.user;
    if (!userData) {
      localStorage.setItem('shieldstack_token', accessToken);
      try {
        userData = await authApi.me();
      } catch (err) {
        localStorage.removeItem('shieldstack_token');
        throw new Error(extractApiError(err, 'Unable to fetch authenticated user profile.'));
      }
    }
    persistSession(accessToken, userData);
    return userData;
  };

  const register = async (payload) => {
    const data = await authApi.register(payload);
    if (data.access_token) {
      const userData = data.user || {
        full_name: payload.full_name,
        email: payload.email,
      };
      persistSession(data.access_token, userData);
      return { authenticated: true, user: userData };
    }
    return { authenticated: false, user: data };
  };

  const logout = useCallback(() => {
    clearSession();
  }, [clearSession]);

  return (
    <AuthContext.Provider
      value={{
        token,
        user,
        loading,
        isAuthenticated: Boolean(token && user),
        login,
        register,
        logout,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) {
    throw new Error('useAuth must be used inside an AuthProvider');
  }
  return ctx;
}
