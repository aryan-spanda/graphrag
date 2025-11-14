import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import axios from 'axios';
import './CourseList.css';

function CourseList() {
  const [courses, setCourses] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const navigate = useNavigate();

  useEffect(() => {
    fetchCourses();
  }, []);

  const fetchCourses = async () => {
    try {
      const response = await axios.get('/api/courses');
      setCourses(response.data.courses);
      setLoading(false);
    } catch (err) {
      setError('Failed to load courses. Make sure the backend is running.');
      setLoading(false);
    }
  };

  const handleCourseClick = (courseId) => {
    navigate(`/course/${courseId}`);
  };

  if (loading) {
    return <div className="container loading">Loading courses...</div>;
  }

  if (error) {
    return (
      <div className="container">
        <div className="error">{error}</div>
      </div>
    );
  }

  return (
    <div className="container">
      <div className="header-with-action">
        <h2>Available Courses</h2>
        <button 
          className="btn-generate" 
          onClick={() => navigate('/generate')}
        >
          ✨ Generate from Handout
        </button>
      </div>
      
      {courses.length === 0 ? (
        <div className="card empty-state">
          <h3>No courses available yet</h3>
          <p>Get started by generating a knowledge graph from a course handout!</p>
          <button 
            className="btn-primary" 
            onClick={() => navigate('/generate')}
          >
            ✨ Generate Your First Course
          </button>
        </div>
      ) : (
        <div className="course-grid">
          {courses.map((course) => (
            <div 
              key={course.id} 
              className="course-card"
              onClick={() => handleCourseClick(course.id)}
            >
              <div className="course-card-header">
                <h3>{course.name}</h3>
                {course.source === 'neo4j' && (
                  <span className="badge badge-neo4j" title="From Neo4j Knowledge Graph">
                    Neo4j
                  </span>
                )}
                {course.source === 'local' && (
                  <span className="badge badge-local" title="Local JSON Graph">
                    Local
                  </span>
                )}
              </div>
              
              {course.source === 'neo4j' ? (
                <div className="course-info">
                  <p className="topic-count">
                    {course.overview_nodes > 0 && `📊 ${course.overview_nodes} overview nodes`}
                    {course.materials_nodes > 0 && ` • 📚 ${course.materials_nodes} material nodes`}
                  </p>
                  {course.description && <p className="course-desc">{course.description}</p>}
                </div>
              ) : (
                <p className="topic-count">{course.topic_count} topics</p>
              )}
              
              <button className="btn-primary">
                View Knowledge Graph →
              </button>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}

export default CourseList;
