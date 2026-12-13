import { createContext, useCallback, useContext, useEffect, useMemo, useState } from "react";
import { setUnauthorizedHandler } from "../api/client.js";
import * as api from "../api/endpoints.js";
import { clearToken, getToken, saveToken } from "../api/token.js";

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  // Loading only while a saved token is being checked; without a token there is nothing to wait for.
  const [loading, setLoading] = useState(() => getToken() !== null);

  useEffect(() => {
    setUnauthorizedHandler(() => setUser(null));
    return () => setUnauthorizedHandler(null);
  }, []);

  useEffect(() => {
    if (getToken() === null) return;
    let active = true;
    api
      .getMe()
      .then((me) => active && setUser(me))
      .catch(() => clearToken())
      .finally(() => active && setLoading(false));
    return () => {
      active = false;
    };
  }, []);

  const login = useCallback(async (email, password) => {
    const { access_token } = await api.login(email, password);
    saveToken(access_token);
    setUser(await api.getMe());
  }, []);

  const register = useCallback(
    async (name, email, password) => {
      await api.register(name, email, password);
      await login(email, password);
    },
    [login],
  );

  const logout = useCallback(() => {
    clearToken();
    setUser(null);
  }, []);

  const value = useMemo(
    () => ({ user, loading, login, register, logout }),
    [user, loading, login, register, logout],
  );
  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth() {
  const context = useContext(AuthContext);
  if (!context) throw new Error("useAuth must be used inside an AuthProvider");
  return context;
}
