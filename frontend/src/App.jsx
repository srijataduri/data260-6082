import {
  useCallback,
  useEffect,
  useState,
} from "react";
import { useDispatch, useSelector } from "react-redux";
import {
  BrowserRouter,
  Navigate,
  Route,
  Routes,
} from "react-router-dom";

import "./App.css";

import {
  getAuthenticationStatus,
  login,
  logout,
} from "./api";

import Agencies from "./pages/Agencies";
import BikeCostAgent from "./pages/BikeCostAgent";
import CreateRecord from "./pages/CreateRecord";
import DeleteRecord from "./pages/DeleteRecord";
import Home from "./pages/Home";
import Login from "./pages/Login";
import UpdateRecord from "./pages/UpdateRecord";

import {
  resetAgencies,
} from "./store/agenciesSlice";

import {
  addIncident,
  editIncident,
  fetchIncidents,
  removeIncident,
  resetIncidents,
} from "./store/incidentsSlice";


function ProtectedRoute({ user, children }) {
  if (!user) {
    return <Navigate to="/login" replace />;
  }

  return children;
}


function App() {
  const dispatch = useDispatch();

  const incidents = useSelector(
    (state) => state.incidents.items,
  );

  const [user, setUser] = useState(null);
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
    return dispatch(fetchIncidents(50)).unwrap();
  }, [dispatch]);

  async function handleLogin(email, password) {
    const result = await login(email, password);
    setUser(result.user);
    return result;
  }

  async function handleLogout() {
    await logout();
    setUser(null);
    dispatch(resetIncidents());
    dispatch(resetAgencies());
  }

  async function handleCreate(incident) {
    return dispatch(addIncident(incident)).unwrap();
  }

  async function handleUpdate(incidentId, incident) {
    return dispatch(
      editIncident({
        incidentId,
        incident,
      }),
    ).unwrap();
  }

  async function handleDelete(incidentId) {
    return dispatch(removeIncident(incidentId)).unwrap();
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
          path="/bike-cost"
          element={
            <ProtectedRoute user={user}>
              <BikeCostAgent
                user={user}
                onLogout={handleLogout}
              />
            </ProtectedRoute>
          }
        />

        <Route
          path="/agencies"
          element={
            <ProtectedRoute user={user}>
              <Agencies
                user={user}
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