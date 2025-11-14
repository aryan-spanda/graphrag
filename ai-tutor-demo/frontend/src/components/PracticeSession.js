import React from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import './PracticeSession.css';

function PracticeSession() {
  const { courseId, topicId } = useParams();
  const navigate = useNavigate();

  return (
    <div className="container">
      <div className="practice-header">
        <button className="btn-secondary" onClick={() => navigate(`/course/${courseId}`)}>
          ← Back to Graph
        </button>
        <h2>Practice Session</h2>
      </div>

      <div className="card">
        <div className="practice-placeholder">
          <h3>🎯 Topic: {topicId}</h3>
          <p>This will integrate with the AI Tutor backend to provide:</p>
          <ul>
            <li>Interactive questions based on the handout</li>
            <li>Hints before direct answers</li>
            <li>Progress tracking</li>
            <li>Prerequisite recommendations</li>
          </ul>
          
          <div className="integration-note">
            <strong>Next Steps:</strong>
            <ol>
              <li>Backend endpoint to stream responses from Gemini</li>
              <li>Chat interface with message history</li>
              <li>Handout content extraction and loading</li>
              <li>Session state management</li>
            </ol>
          </div>
        </div>
      </div>
    </div>
  );
}

export default PracticeSession;
