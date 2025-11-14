import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import axios from 'axios';
import './GenerateGraph.css';

function GenerateGraph() {
  const navigate = useNavigate();
  const [file, setFile] = useState(null);
  const [courseName, setCourseName] = useState('');
  const [courseId, setCourseId] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [progress, setProgress] = useState('');

  const handleFileChange = (e) => {
    const selectedFile = e.target.files[0];
    if (selectedFile) {
      // Validate file type
      const validTypes = ['.pdf', '.docx', '.txt'];
      const fileExt = selectedFile.name.substring(selectedFile.name.lastIndexOf('.')).toLowerCase();
      
      if (!validTypes.includes(fileExt)) {
        setError('Please upload a PDF, DOCX, or TXT file');
        setFile(null);
        return;
      }
      
      setFile(selectedFile);
      setError(null);
    }
  };

  const handleCourseNameChange = (e) => {
    setCourseName(e.target.value);
    
    // Auto-generate course ID from name
    const autoId = e.target.value
      .toLowerCase()
      .replace(/[^a-z0-9\s]/g, '')
      .replace(/\s+/g, '_')
      .substring(0, 50);
    
    if (!courseId) {
      setCourseId(autoId);
    }
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    
    if (!file || !courseName || !courseId) {
      setError('Please fill in all fields');
      return;
    }

    setLoading(true);
    setError(null);
    setProgress('Uploading handout...');

    const formData = new FormData();
    formData.append('file', file);
    formData.append('course_name', courseName);
    formData.append('course_id', courseId);

    // Debug: Log what we're sending
    console.log('FormData contents:');
    console.log('  file:', file ? `${file.name} (${file.size} bytes)` : 'NULL/UNDEFINED');
    console.log('  course_name:', courseName);
    console.log('  course_id:', courseId);
    for (let [key, value] of formData.entries()) {
      console.log(`  FormData ${key}:`, value instanceof File ? `File: ${value.name}` : value);
    }

    try {
      setProgress('Analyzing handout with AI...');
      
      const response = await axios.post('http://localhost:8000/api/courses/generate', formData, {
        // Don't set Content-Type manually - let axios set it with the correct boundary
        timeout: 120000 // 2 minute timeout
      });

      setProgress('Knowledge graph generated!');
      
      // Show success message
      const data = response.data;
      alert(
        `✅ Success!\n\n` +
        `Course: ${data.course_name}\n` +
        `Topics: ${data.topics_found}\n` +
        `Prerequisites: ${data.prerequisites_found}\n` +
        `Clusters: ${data.clusters.join(', ')}`
      );
      
      // Navigate to the generated course
      navigate(`/course/${courseId}`);
      
    } catch (err) {
      console.error('Generation error:', err);
      console.error('Full error response:', err.response);
      
      let errorMsg = 'Generation failed';
      if (err.response?.data?.detail) {
        // Handle array of errors from FastAPI
        if (Array.isArray(err.response.data.detail)) {
          const errors = err.response.data.detail.map(e => 
            `${e.loc?.join('.') || 'field'}: ${e.msg}`
          ).join('\n');
          errorMsg = `Validation Error:\n${errors}`;
        } else if (typeof err.response.data.detail === 'string') {
          errorMsg = err.response.data.detail;
        } else {
          errorMsg = JSON.stringify(err.response.data.detail);
        }
      } else if (err.response?.data?.message) {
        errorMsg = err.response.data.message;
      } else if (err.message) {
        errorMsg = err.message;
      }
      
      alert(`❌ Error: ${errorMsg}`);
      setError(errorMsg);
      setProgress('');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="generate-container">
      <div className="generate-header">
        <button className="btn-back" onClick={() => navigate('/')}>
          ← Back to Courses
        </button>
        <h2>Generate Knowledge Graph from Handout</h2>
        <p className="subtitle">Use AI to automatically create a knowledge graph from your course materials</p>
      </div>

      <div className="generate-content">
        <div className="info-card">
          <h3>📚 How it works</h3>
          <ol>
            <li>Upload your course handout (PDF, DOCX, or TXT)</li>
            <li>AI analyzes the content and identifies topics</li>
            <li>AI determines prerequisite relationships</li>
            <li>Knowledge graph is generated and saved</li>
            <li>View and interact with the graph immediately!</li>
          </ol>
          <p className="note">
            <strong>Note:</strong> Generation takes 30-60 seconds. The AI will identify
            topics, prerequisites, and categories from your handout.
          </p>
        </div>

        <form className="generate-form" onSubmit={handleSubmit}>
          <div className="form-group">
            <label htmlFor="courseName">
              Course Name <span className="required">*</span>
            </label>
            <input
              id="courseName"
              type="text"
              value={courseName}
              onChange={handleCourseNameChange}
              placeholder="e.g., MATH 101: Calculus I"
              disabled={loading}
              required
            />
            <span className="hint">This will be displayed in the course list</span>
          </div>

          <div className="form-group">
            <label htmlFor="courseId">
              Course ID <span className="required">*</span>
            </label>
            <input
              id="courseId"
              type="text"
              value={courseId}
              onChange={(e) => setCourseId(e.target.value.toLowerCase().replace(/\s+/g, '_'))}
              placeholder="e.g., math_101"
              disabled={loading}
              required
            />
            <span className="hint">Lowercase with underscores, e.g., "math_101"</span>
          </div>

          <div className="form-group">
            <label htmlFor="file">
              Course Handout <span className="required">*</span>
            </label>
            <div className="file-input-wrapper">
              <input
                id="file"
                type="file"
                accept=".pdf,.docx,.txt"
                onChange={handleFileChange}
                disabled={loading}
                required
              />
              {file && (
                <div className="file-info">
                  📄 {file.name} ({(file.size / 1024).toFixed(0)} KB)
                </div>
              )}
            </div>
            <span className="hint">Supported formats: PDF, DOCX, TXT</span>
          </div>

          {error && (
            <div className="error-message">
              ❌ {typeof error === 'string' ? error : JSON.stringify(error)}
            </div>
          )}

          {progress && (
            <div className="progress-message">
              <div className="spinner"></div>
              {progress}
            </div>
          )}

          <div className="form-actions">
            <button
              type="button"
              className="btn-secondary"
              onClick={() => navigate('/')}
              disabled={loading}
            >
              Cancel
            </button>
            <button
              type="submit"
              className="btn-primary"
              disabled={loading || !file}
            >
              {loading ? 'Generating...' : '✨ Generate Knowledge Graph'}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}

export default GenerateGraph;
