import { useState } from "react";
import "./Navbar.css";

function Navbar({ userName, setLogoutTrigger, setLoginState }) {
  const [selected, setSelected] = useState("Filter");
  const [isOpen, setIsOpen] = useState(false);
  const [showProfile, setShowProfile] = useState(false);

  return (
    <nav className="navbar">
      <div className="dropdown-container">
        <button className="dropdown-button" onClick={() => setIsOpen(!isOpen)}>
          {selected}
        </button>
        {isOpen && (
          <ul className="dropdown-menu">
            <li onClick={() => { setSelected("Risk"); setIsOpen(false); }}>Risk</li>
            <li onClick={() => { setSelected("Safe"); setIsOpen(false); }}>Safe</li>
          </ul>
        )}
      </div>

      <div className="profile-container">
        <button className="profile-button" onClick={() => setShowProfile(!showProfile)}>👤</button>

        {showProfile && (
          <div className="profile-popup">
            <h3>Your profile</h3>
            <p>Username: {userName}</p>
            <button className="close-btn" onClick={() => setShowProfile(false)}>Close</button>
            <button className="logout-btn" onClick={() => {
              setLogoutTrigger(true)
              setLoginState(null)
            }}>Logout</button>
          </div>
        )}
      </div>
    </nav >
  );
}

export default Navbar;
