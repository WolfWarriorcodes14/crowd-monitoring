import { useState, useEffect } from "react";
import "./App.css";
import Cameracomp from "./components/Cameracomp";
import Cameradisplay from "./components/Cameradisplay";
import Navbar from "./components/Navbar";
import IndivCameraDisplay from "./components/IndivCameraDisplay";
import LoginScreen from "./components/LoginScreen";

function App() {
  const [selectedVideo, setSelectedVideo] = useState(null);
  const [noCameras, setNoCameras] = useState(0);
  const [logoutTrigger, setLogoutTrigger] = useState(false)
  const [userLoggedIn, setLoginState] = useState(null)

  useEffect(() => {
    const fetchCameraCount = async () => {
      try {
        const res = await fetch('/api/cameras');
        const data = await res.json();
        setNoCameras(() => data.count);
      } catch (err) {
        console.error('Error fetching camera count:', err);
      }
    };
    fetchCameraCount();
  }, []);

  return (
    userLoggedIn === null ? <LoginScreen onLoginSuccess={setLoginState} /> : (
      <div className="App">
        <Navbar userName={userLoggedIn} setLogoutTrigger={setLogoutTrigger} setLoginState={setLoginState} />
        {selectedVideo != null ? (
          <IndivCameraDisplay
            video={selectedVideo}
            onBack={() => setSelectedVideo(null)}
          />
        ) : (
          <Cameradisplay>
            {[...Array(noCameras)].map((_, index) => (
              <Cameracomp
                key={index}
                onClick={() => setSelectedVideo(index)}
              />
            ))}
          </Cameradisplay>
        )}
      </div>
    ))
}

export default App;
