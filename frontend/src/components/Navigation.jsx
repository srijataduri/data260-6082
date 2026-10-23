import { NavLink } from "react-router-dom";

function Navigation({ user, onLogout }) {
  return (
    <header className="site-header">
      <div>
        <p className="eyebrow">Municipal Transit Incidents</p>
        <h1>Incident Manager</h1>
      </div>

      <nav aria-label="Primary navigation">
        <NavLink to="/">
          Home
        </NavLink>

        <NavLink to="/create">
          Create
        </NavLink>

        <NavLink to="/update">
          Update
        </NavLink>

        <NavLink to="/delete">
          Delete
        </NavLink>

        <NavLink to="/agencies">
          Agencies
        </NavLink>

        <NavLink to="/bike-cost">
          Bike Cost Agent
        </NavLink>
      </nav>

      <div className="user-controls">
        <span>
          Signed in as <strong>{user.name}</strong>
        </span>

        <button
          className="secondary-button"
          type="button"
          onClick={onLogout}
        >
          Log out
        </button>
      </div>
    </header>
  );
}

export default Navigation;