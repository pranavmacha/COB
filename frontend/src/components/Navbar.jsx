import { Link, useLocation } from 'react-router-dom'

function Navbar() {
    const location = useLocation()

    const isActive = (path) => location.pathname === path ? 'active' : ''

    return (
        <nav className="navbar">
            <div className="container navbar-content">
                <Link to="/" className="navbar-brand">
                    ⚔️ BOT ARENA
                </Link>
                <ul className="navbar-links">
                    <li>
                        <Link to="/" className={isActive('/')}>Home</Link>
                    </li>
                    <li>
                        <Link to="/register" className={isActive('/register')}>Register</Link>
                    </li>
                    <li>
                        <Link to="/dashboard" className={isActive('/dashboard')}>Dashboard</Link>
                    </li>
                    <li>
                        <Link to="/leaderboard" className={isActive('/leaderboard')}>Leaderboard</Link>
                    </li>
                    <li>
                        <Link to="/admin" className={isActive('/admin')}>Admin</Link>
                    </li>
                </ul>
            </div>
        </nav>
    )
}

export default Navbar
