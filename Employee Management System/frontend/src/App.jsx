import { Link, NavLink, Route, Routes } from 'react-router-dom';
import { BriefcaseBusiness, LayoutDashboard, UsersRound, UserPlus } from 'lucide-react';
import Home from './components/Home';
import DisplayEmployee from './components/DisplayEmployee';
import EmployeeForm from './components/EmployeeForm';

export default function App() {
  return (
    <div className="app-shell">
      <aside className="sidebar">
        <Link to="/" className="brand-lockup">
          <span className="brand-mark"><BriefcaseBusiness size={19} /></span>
          <span className="brand-copy">FIELDNOTE<span>PEOPLE OPERATIONS</span></span>
        </Link>
        <p className="sidebar-label">WORKSPACE</p>
        <nav className="side-nav" aria-label="Main navigation">
          <NavLink to="/" end className={({ isActive }) => `nav-link${isActive ? ' active' : ''}`}>
            <LayoutDashboard size={17} /> Overview
          </NavLink>
          <NavLink to="/employees" className={({ isActive }) => `nav-link${isActive ? ' active' : ''}`}>
            <UsersRound size={17} /> Directory
          </NavLink>
        </nav>
        <div className="sidebar-foot">
          <span className="status-indicator" />
          <span>Employee records</span>
          <small>LOCAL WORKSPACE</small>
        </div>
      </aside>

      <div className="main-shell">
        <header className="topbar">
          <div className="topbar-label"><span className="status-indicator" /> PEOPLE OPERATIONS</div>
          <Link to="/employees/new" className="button button-primary topbar-action">
            <UserPlus size={16} /> Add employee
          </Link>
        </header>
        <main className="page-content">
          <Routes>
            <Route path="/" element={<Home />} />
            <Route path="/employees" element={<DisplayEmployee />} />
            <Route path="/employees/new" element={<EmployeeForm />} />
            <Route path="/employees/:id/edit" element={<EmployeeForm />} />
            <Route path="/employees/:id" element={<DisplayEmployee />} />
          </Routes>
        </main>
        <footer className="page-footer">FIELDNOTE <span>EMPLOYEE DIRECTORY</span></footer>
      </div>
    </div>
  );
}
