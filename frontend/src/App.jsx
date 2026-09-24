import {
  useCallback,
  useEffect,
  useState,
} from "react";
import {
  BrowserRouter,
  Navigate,
  Route,
  Routes,
} from "react-router-dom";

import "./App.css";

import {
  createIncident,
  deleteIncident,
  getAuthenticationStatus,
  getIncidents,
  login,
  logout,
  updateIncident,
} from "./api";
import CreateRecord from "./pages/CreateRecord";
import DeleteRecord from "./pages/DeleteRecord";
import Home from "./pages/Home";
import Login from "./pages/Login";
import UpdateRecord from "./pages/UpdateRecord";


function ProtectedRoute({ user, children }) {
  if (!user) {
    return <Navigate to="/login" replace />;
  }

  return children;
}


function App() {
  const [user, setUser] = useState(null);
  const [incidents, setIncidents] = useState([]);
  const [checkingAuthentication, setCheckingAuthentication] =
    useState(true);

  useEffect(() => {
    async function checkAuthentication() {
      try {
        const result = await getAuthenticationStatus();
        setUser(result.user);
      } catch {
        setUser(null);
      } finally {
        setCheckingAuthentication(false);
      }
    }

    checkAuthentication();
  }, []);

  const refreshIncidents = useCallback(async () => {
    const records = await getIncidents(50);
    setIncidents(records);
    return records;
  }, []);

  async function handleLogin(email, password) {
    const result = await login(email, password);
    setUser(result.user);
    return result;
  }

  async function handleLogout() {
    await logout();
    setUser(null);
    setIncidents([]);
  }

  async function handleCreate(incident) {
    const createdIncident = await createIncident(incident);
    await refreshIncidents();
    return createdIncident;
  }

  async function handleUpdate(incidentId, incident) {
    const updatedIncident = await updateIncident(
      incidentId,
      incident,
    );

    await refreshIncidents();
    return updatedIncident;
  }

  async function handleDelete(incidentId) {
    const result = await deleteIncident(incidentId);
    await refreshIncidents();
    return result;
  }

  if (checkingAuthentication) {
    return (
      <main className="auth-page">
        <section className="card auth-card">
          <p>Checking authentication...</p>
        </section>
      </main>
    );
  }

  return (
    <BrowserRouter>
      <Routes>
        <Route
          path="/login"
          element={
            user ? (
              <Navigate to="/" replace />
            ) : (
              <Login onLogin={handleLogin} />
            )
          }
        />

        <Route
          path="/"
          element={
            <ProtectedRoute user={user}>
              <Home
                user={user}
                incidents={incidents}
                refreshIncidents={refreshIncidents}
                onLogout={handleLogout}
              />
            </ProtectedRoute>
          }
        />

        <Route
          path="/create"
          element={
            <ProtectedRoute user={user}>
              <CreateRecord
                user={user}
                onCreate={handleCreate}
                onLogout={handleLogout}
              />
            </ProtectedRoute>
          }
        />

        <Route
          path="/update"
          element={
            <ProtectedRoute user={user}>
              <UpdateRecord
                user={user}
                incidents={incidents}
                refreshIncidents={refreshIncidents}
                onUpdate={handleUpdate}
                onLogout={handleLogout}
              />
            </ProtectedRoute>
          }
        />

        <Route
          path="/delete"
          element={
            <ProtectedRoute user={user}>
              <DeleteRecord
                user={user}
                incidents={incidents}
                refreshIncidents={refreshIncidents}
                onDelete={handleDelete}
                onLogout={handleLogout}
              />
            </ProtectedRoute>
          }
        />

        <Route
          path="*"
          element={
            <Navigate
              to={user ? "/" : "/login"}
              replace
            />
          }
        />
      </Routes>
    </BrowserRouter>
  );
}

export default App;