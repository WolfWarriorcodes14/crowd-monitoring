import React, { useEffect } from 'react';
import "./IndivCameraDisplay.css";
import Heatmap from './Heatmap';

const IndivCameraDisplay = ({ video, onBack }) => {
  useEffect(() => {
    const switchCamera = async () => {
      try {
        await fetch(`/api/switch_camera/${video}`, { method: 'POST' });
        console.log(`✅ Switched to camera ${video}`);
      } catch (err) {
        console.error('🎥 Error switching camera:', err);
      }
    };
    switchCamera();
  }, [video]);

  return (
    <div className="indiv-camera-display">
      <div className="header">
        <button className='backBtn' onClick={onBack}>⬅ Back</button>
        <h2 className='preview'>{video} Heatmap View</h2>
        <div className="spacer"></div>
      </div>

      <div className="grid-contain">
        <div className="grid-item video-container">
          <Heatmap video={video} />
        </div>
      </div>
    </div>
  );
};

export default IndivCameraDisplay;