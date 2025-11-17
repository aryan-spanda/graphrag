import React from 'react';
import { BrowserRouter as Router, Routes, Route } from 'react-router-dom';
import CourseList from './components/CourseList';
import KnowledgeGraph from './components/KnowledgeGraph';
import TopicDetailView from './components/TopicDetailView';
import PracticeSession from './components/PracticeSession';
import GenerateGraph from './components/GenerateGraph';
import './App.css';

function App() {
  return (
    <Router>
      <div className="App">
        <header className="App-header">
          <h1>🎓 AI Tutor</h1>
          <p>Interactive Learning with Knowledge Graphs</p>
        </header>
        
        <Routes>
          <Route path="/" element={<CourseList />} />
          <Route path="/generate" element={<GenerateGraph />} />
          <Route path="/course/:courseId" element={<KnowledgeGraph />} />
          <Route path="/course/:courseId/topic/:topicName" element={<TopicDetailView />} />
          <Route path="/practice/:courseId/:topicId" element={<PracticeSession />} />
        </Routes>
      </div>
    </Router>
  );
}

export default App;
