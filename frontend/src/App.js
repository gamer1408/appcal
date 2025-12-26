import React, { useState, useRef, useEffect } from 'react';
import './App.css';
import axios from 'axios';

const API_URL = process.env.REACT_APP_BACKEND_URL || 'http://localhost:8001';

function App() {
  // State Management
  const [currentView, setCurrentView] = useState('landing'); // landing, profile, scan, results, history
  const [userId, setUserId] = useState(localStorage.getItem('nutrition_user_id') || null);
  const [userProfile, setUserProfile] = useState(null);
  const [scanHistory, setScanHistory] = useState([]);
  const [currentAnalysis, setCurrentAnalysis] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  
  // Camera state
  const [cameraActive, setCameraActive] = useState(false);
  const [capturedImage, setCapturedImage] = useState(null);
  const [uploadedImage, setUploadedImage] = useState(null);
  const videoRef = useRef(null);
  const canvasRef = useRef(null);
  const fileInputRef = useRef(null);
  const streamRef = useRef(null);

  // Load user profile on mount
  useEffect(() => {
    if (userId) {
      loadUserProfile();
    }
  }, [userId]);

  // Cleanup camera stream
  useEffect(() => {
    return () => {
      if (streamRef.current) {
        streamRef.current.getTracks().forEach(track => track.stop());
      }
    };
  }, []);

  // API Functions
  const loadUserProfile = async () => {
    try {
      const response = await axios.get(`${API_URL}/api/users/${userId}`);
      setUserProfile(response.data.user);
    } catch (err) {
      console.error('Error loading user profile:', err);
    }
  };

  const createUserProfile = async (profileData) => {
    try {
      setLoading(true);
      setError(null);
      const response = await axios.post(`${API_URL}/api/users`, profileData);
      const newUserId = response.data.user.user_id;
      setUserId(newUserId);
      setUserProfile(response.data.user);
      localStorage.setItem('nutrition_user_id', newUserId);
      setCurrentView('scan');
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to create profile');
    } finally {
      setLoading(false);
    }
  };

  const analyzeFood = async (imageBase64) => {
    try {
      setLoading(true);
      setError(null);
      const response = await axios.post(`${API_URL}/api/analyze-food`, {
        user_id: userId,
        image_base64: imageBase64
      });
      setCurrentAnalysis(response.data);
      setCurrentView('results');
      loadScanHistory();
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to analyze food');
    } finally {
      setLoading(false);
    }
  };

  const loadScanHistory = async () => {
    try {
      const response = await axios.get(`${API_URL}/api/scans/${userId}`);
      setScanHistory(response.data.scans);
    } catch (err) {
      console.error('Error loading scan history:', err);
    }
  };

  // Camera Functions
  const startCamera = async () => {
    try {
      const stream = await navigator.mediaDevices.getUserMedia({
        video: { facingMode: 'environment', width: 1920, height: 1080 }
      });
      streamRef.current = stream;
      if (videoRef.current) {
        videoRef.current.srcObject = stream;
      }
      setCameraActive(true);
      setCapturedImage(null);
    } catch (err) {
      setError('Could not access camera. Please check permissions.');
      console.error('Camera error:', err);
    }
  };

  const stopCamera = () => {
    if (streamRef.current) {
      streamRef.current.getTracks().forEach(track => track.stop());
      streamRef.current = null;
    }
    if (videoRef.current) {
      videoRef.current.srcObject = null;
    }
    setCameraActive(false);
  };

  const capturePhoto = () => {
    if (videoRef.current && canvasRef.current) {
      const video = videoRef.current;
      const canvas = canvasRef.current;
      canvas.width = video.videoWidth;
      canvas.height = video.videoHeight;
      const ctx = canvas.getContext('2d');
      ctx.drawImage(video, 0, 0);
      const imageData = canvas.toDataURL('image/jpeg', 0.8);
      const base64 = imageData.split(',')[1];
      setCapturedImage(imageData);
      stopCamera();
      return base64;
    }
  };

  const handleFileUpload = (event) => {
    const file = event.target.files[0];
    if (file) {
      const reader = new FileReader();
      reader.onload = (e) => {
        const imageData = e.target.result;
        const base64 = imageData.split(',')[1];
        setUploadedImage(imageData);
        setCapturedImage(imageData);
      };
      reader.readAsDataURL(file);
    }
  };

  const handleAnalyze = () => {
    if (capturedImage) {
      const base64 = capturedImage.split(',')[1];
      analyzeFood(base64);
    }
  };

  const resetScan = () => {
    setCapturedImage(null);
    setUploadedImage(null);
    setError(null);
  };

  // Render Functions
  const renderLanding = () => (
    <div className="landing-container">
      <div className="hero-section">
        <div className="hero-content">
          <h1 className="brand-display">Nutrition Intelligence</h1>
          <p className="hero-subtitle">
            Not what you eat today — what it does in 5 years
          </p>
          <p className="body-large" style={{ marginTop: '24px', color: 'var(--text-secondary)' }}>
            Scan food labels and discover the real health impact. Understand how ingredients affect your body over time, not just calories.
          </p>
          <div style={{ marginTop: '48px', display: 'flex', gap: '16px', flexWrap: 'wrap', justifyContent: 'center' }}>
            <button className="btn-primary" onClick={() => setCurrentView('profile')}>
              Get Started
            </button>
            {userId && (
              <button className="btn-secondary" onClick={() => setCurrentView('scan')}>
                Go to Scanner
              </button>
            )}
          </div>
        </div>
      </div>

      <div className="features-section">
        <div className="container">
          <h2 className="heading-2" style={{ textAlign: 'center', marginBottom: '48px' }}>
            How It Works
          </h2>
          <div className="company-grid">
            <div className="service-card">
              <div className="feature-icon">📸</div>
              <h3 className="service-card-title">Scan Food Labels</h3>
              <p className="service-card-description">
                Take a photo of any nutrition label or ingredient list. Our AI analyzes everything instantly.
              </p>
            </div>
            <div className="service-card">
              <div className="feature-icon">🧬</div>
              <h3 className="service-card-title">Biological Impact Analysis</h3>
              <p className="service-card-description">
                Understand what ingredients do to your body, from blood sugar to organ stress.
              </p>
            </div>
            <div className="service-card">
              <div className="feature-icon">⏰</div>
              <h3 className="service-card-title">Long-Term Effects</h3>
              <p className="service-card-description">
                See how small amounts accumulate over time and affect your health over years.
              </p>
            </div>
          </div>
        </div>
      </div>
    </div>
  );

  const renderProfile = () => (
    <div className="profile-container">
      <div className="container" style={{ maxWidth: '600px', padding: '48px 24px' }}>
        <h2 className="heading-2" style={{ marginBottom: '32px', textAlign: 'center' }}>
          Create Your Profile
        </h2>
        <form onSubmit={(e) => {
          e.preventDefault();
          const formData = new FormData(e.target);
          const profileData = {
            name: formData.get('name'),
            age: parseInt(formData.get('age')),
            gender: formData.get('gender'),
            weight: parseFloat(formData.get('weight')),
            height: parseFloat(formData.get('height')),
            activity_level: formData.get('activity_level'),
            goal_weight: formData.get('goal_weight') ? parseFloat(formData.get('goal_weight')) : null
          };
          createUserProfile(profileData);
        }} className="profile-form">
          <div className="form-group">
            <label htmlFor="name">Name</label>
            <input type="text" id="name" name="name" required className="form-input" />
          </div>

          <div className="form-row">
            <div className="form-group">
              <label htmlFor="age">Age</label>
              <input type="number" id="age" name="age" required min="1" max="120" className="form-input" />
            </div>
            <div className="form-group">
              <label htmlFor="gender">Gender</label>
              <select id="gender" name="gender" required className="form-input">
                <option value="">Select</option>
                <option value="male">Male</option>
                <option value="female">Female</option>
              </select>
            </div>
          </div>

          <div className="form-row">
            <div className="form-group">
              <label htmlFor="weight">Weight (kg)</label>
              <input type="number" id="weight" name="weight" required min="20" max="300" step="0.1" className="form-input" />
            </div>
            <div className="form-group">
              <label htmlFor="height">Height (cm)</label>
              <input type="number" id="height" name="height" required min="50" max="250" step="0.1" className="form-input" />
            </div>
          </div>

          <div className="form-group">
            <label htmlFor="activity_level">Activity Level</label>
            <select id="activity_level" name="activity_level" required className="form-input">
              <option value="">Select</option>
              <option value="sedentary">Sedentary (little or no exercise)</option>
              <option value="light">Light (exercise 1-3 days/week)</option>
              <option value="moderate">Moderate (exercise 3-5 days/week)</option>
              <option value="active">Active (exercise 6-7 days/week)</option>
              <option value="very_active">Very Active (intense exercise daily)</option>
            </select>
          </div>

          <div className="form-group">
            <label htmlFor="goal_weight">Goal Weight (kg) - Optional</label>
            <input type="number" id="goal_weight" name="goal_weight" min="20" max="300" step="0.1" className="form-input" />
          </div>

          {error && <div className="error-message">{error}</div>}

          <button type="submit" className="btn-primary" disabled={loading} style={{ width: '100%', marginTop: '24px' }}>
            {loading ? 'Creating Profile...' : 'Create Profile'}
          </button>

          <button type="button" className="btn-secondary" onClick={() => setCurrentView('landing')} style={{ width: '100%', marginTop: '16px' }}>
            Back
          </button>
        </form>
      </div>
    </div>
  );

  const renderScanner = () => (
    <div className="scanner-container">
      <div className="container" style={{ maxWidth: '800px', padding: '48px 24px' }}>
        <h2 className="heading-2" style={{ marginBottom: '32px', textAlign: 'center' }}>
          Scan Food Label
        </h2>

        {userProfile && (
          <div className="profile-summary">
            <h3 className="heading-4">Your Daily Goal</h3>
            <div className="calorie-goal">
              <div className="calorie-number">{userProfile.calorie_goal?.daily_calories || 0}</div>
              <div className="calorie-label">calories/day</div>
              <div className="goal-type">{userProfile.calorie_goal?.description || ''}</div>
            </div>
          </div>
        )}

        {!capturedImage && (
          <div className="scan-options">
            <div className="camera-section">
              <video 
                ref={videoRef} 
                autoPlay 
                playsInline
                style={{ display: cameraActive ? 'block' : 'none' }}
                className="camera-view"
              />
              <canvas ref={canvasRef} style={{ display: 'none' }} />
              
              {!cameraActive ? (
                <div className="scan-actions">
                  <button className="btn-primary" onClick={startCamera}>
                    📸 Open Camera
                  </button>
                  <button className="btn-secondary" onClick={() => fileInputRef.current?.click()}>
                    📁 Upload Image
                  </button>
                  <input 
                    ref={fileInputRef}
                    type="file" 
                    accept="image/*" 
                    onChange={handleFileUpload}
                    style={{ display: 'none' }}
                  />
                </div>
              ) : (
                <div className="scan-actions">
                  <button className="btn-primary" onClick={capturePhoto}>
                    Capture Photo
                  </button>
                  <button className="btn-secondary" onClick={stopCamera}>
                    Cancel
                  </button>
                </div>
              )}
            </div>
          </div>
        )}

        {capturedImage && (
          <div className="captured-preview">
            <img src={capturedImage} alt="Captured food" className="preview-image" />
            <div className="scan-actions">
              <button className="btn-primary" onClick={handleAnalyze} disabled={loading}>
                {loading ? 'Analyzing...' : 'Analyze Food'}
              </button>
              <button className="btn-secondary" onClick={resetScan}>
                Retake
              </button>
            </div>
          </div>
        )}

        {error && <div className="error-message" style={{ marginTop: '24px' }}>{error}</div>}

        <div style={{ marginTop: '32px', display: 'flex', gap: '16px', justifyContent: 'center' }}>
          <button className="btn-secondary" onClick={() => { setCurrentView('history'); loadScanHistory(); }}>
            View History
          </button>
          <button className="btn-secondary" onClick={() => setCurrentView('landing')}>
            Home
          </button>
        </div>
      </div>
    </div>
  );

  const renderResults = () => {
    if (!currentAnalysis) return null;
    const analysis = currentAnalysis.analysis;

    return (
      <div className="results-container">
        <div className="container" style={{ maxWidth: '900px', padding: '48px 24px' }}>
          <h2 className="heading-2" style={{ marginBottom: '32px', textAlign: 'center' }}>
            Analysis Results
          </h2>

          {analysis.product_name && (
            <div className="result-card">
              <h3 className="heading-3">{analysis.product_name || analysis['Product Name'] || 'Food Product'}</h3>
            </div>
          )}

          {analysis.nutrition_facts && (
            <div className="result-card">
              <h4 className="heading-4">Nutrition Facts</h4>
              <div className="nutrition-grid">
                {Object.entries(analysis.nutrition_facts).map(([key, value]) => (
                  <div key={key} className="nutrition-item">
                    <span className="nutrition-label">{key}</span>
                    <span className="nutrition-value">{value}</span>
                  </div>
                ))}
              </div>
            </div>
          )}

          {(analysis.short_term_impact || analysis['Short-term Health Impact']) && (
            <div className="result-card impact-card short-term">
              <h4 className="heading-4">⚡ Short-term Impact (Within Hours)</h4>
              <div className="impact-content">
                {typeof (analysis.short_term_impact || analysis['Short-term Health Impact']) === 'object' ? (
                  Object.entries(analysis.short_term_impact || analysis['Short-term Health Impact']).map(([key, value]) => (
                    <div key={key} className="impact-item">
                      <strong>{key}:</strong> {value}
                    </div>
                  ))
                ) : (
                  <p>{analysis.short_term_impact || analysis['Short-term Health Impact']}</p>
                )}
              </div>
            </div>
          )}

          {(analysis.long_term_impact || analysis['Long-term Health Impact']) && (
            <div className="result-card impact-card long-term">
              <h4 className="heading-4">🧬 Long-term Impact (Months/Years)</h4>
              <div className="impact-content">
                {typeof (analysis.long_term_impact || analysis['Long-term Health Impact']) === 'object' ? (
                  Object.entries(analysis.long_term_impact || analysis['Long-term Health Impact']).map(([key, value]) => (
                    <div key={key} className="impact-item">
                      <strong>{key}:</strong> {value}
                    </div>
                  ))
                ) : (
                  <p>{analysis.long_term_impact || analysis['Long-term Health Impact']}</p>
                )}
              </div>
            </div>
          )}

          {(analysis.cumulative_risk_score || analysis['Cumulative Risk Score']) && (
            <div className="result-card risk-score">
              <h4 className="heading-4">Risk Score</h4>
              <div className="risk-meter">
                <div className="risk-bar" style={{ width: `${(analysis.cumulative_risk_score || analysis['Cumulative Risk Score']) * 10}%` }} />
              </div>
              <div className="risk-value">{analysis.cumulative_risk_score || analysis['Cumulative Risk Score']}/10</div>
            </div>
          )}

          {(analysis.human_friendly_summary || analysis['Human-Friendly Summary']) && (
            <div className="result-card summary-card">
              <h4 className="heading-4">What This Means for You</h4>
              <p className="body-large">{analysis.human_friendly_summary || analysis['Human-Friendly Summary']}</p>
            </div>
          )}

          {(analysis.health_recommendation || analysis['Health Recommendation']) && (
            <div className="result-card recommendation-card">
              <h4 className="heading-4">Recommendation</h4>
              <p className="body-large">{analysis.health_recommendation || analysis['Health Recommendation']}</p>
            </div>
          )}

          {analysis.raw_response && (
            <div className="result-card">
              <h4 className="heading-4">Analysis</h4>
              <pre className="raw-response">{analysis.raw_response}</pre>
            </div>
          )}

          <div style={{ marginTop: '32px', display: 'flex', gap: '16px', justifyContent: 'center', flexWrap: 'wrap' }}>
            <button className="btn-primary" onClick={() => { setCurrentView('scan'); resetScan(); }}>
              Scan Another
            </button>
            <button className="btn-secondary" onClick={() => { setCurrentView('history'); loadScanHistory(); }}>
              View History
            </button>
            <button className="btn-secondary" onClick={() => setCurrentView('landing')}>
              Home
            </button>
          </div>
        </div>
      </div>
    );
  };

  const renderHistory = () => (
    <div className="history-container">
      <div className="container" style={{ maxWidth: '900px', padding: '48px 24px' }}>
        <h2 className="heading-2" style={{ marginBottom: '32px', textAlign: 'center' }}>
          Scan History
        </h2>

        {scanHistory.length === 0 ? (
          <div className="empty-state">
            <p className="body-large">No scans yet. Start by scanning your first food item!</p>
            <button className="btn-primary" onClick={() => setCurrentView('scan')} style={{ marginTop: '24px' }}>
              Start Scanning
            </button>
          </div>
        ) : (
          <div className="history-grid">
            {scanHistory.map((scan) => (
              <div key={scan.scan_id} className="history-card">
                <div className="history-date">{new Date(scan.timestamp).toLocaleDateString()}</div>
                <h4 className="heading-4">
                  {scan.analysis_result?.product_name || scan.analysis_result?.['Product Name'] || 'Food Item'}
                </h4>
                <button 
                  className="btn-secondary" 
                  onClick={() => {
                    setCurrentAnalysis({ analysis: scan.analysis_result });
                    setCurrentView('results');
                  }}
                  style={{ marginTop: '16px', width: '100%' }}
                >
                  View Details
                </button>
              </div>
            ))}
          </div>
        )}

        <div style={{ marginTop: '32px', display: 'flex', gap: '16px', justifyContent: 'center' }}>
          <button className="btn-secondary" onClick={() => setCurrentView('scan')}>
            New Scan
          </button>
          <button className="btn-secondary" onClick={() => setCurrentView('landing')}>
            Home
          </button>
        </div>
      </div>
    </div>
  );

  // Main Render
  return (
    <div className="App">
      {currentView === 'landing' && renderLanding()}
      {currentView === 'profile' && renderProfile()}
      {currentView === 'scan' && renderScanner()}
      {currentView === 'results' && renderResults()}
      {currentView === 'history' && renderHistory()}
    </div>
  );
}

export default App;