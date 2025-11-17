import React, { useState, useEffect } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { Network, DataSet } from 'vis-network/standalone';
import './TopicDetailView.css';

const TopicDetailView = () => {
  const { courseId, topicName } = useParams();
  const navigate = useNavigate();
  const [graphData, setGraphData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [network, setNetwork] = useState(null);
  const networkRef = React.useRef(null);

  useEffect(() => {
    fetchTopicMaterials();
  }, [courseId, topicName]);

  useEffect(() => {
    if (graphData && graphData.nodes && graphData.nodes.length > 0 && networkRef.current) {
      initializeNetwork(graphData);
    }
  }, [graphData]);

  const fetchTopicMaterials = async () => {
    try {
      setLoading(true);
      setError(null);
      
      const response = await fetch(
        `/api/courses/${courseId}/topic/${encodeURIComponent(topicName)}/materials`
      );
      
      if (!response.ok) {
        if (response.status === 404) {
          throw new Error('No materials available for this topic yet. Materials need to be processed first.');
        }
        throw new Error(`Failed to fetch materials: ${response.statusText}`);
      }
      
      const data = await response.json();
      setGraphData(data);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  const initializeNetwork = (data) => {
    if (!data || !data.nodes || data.nodes.length === 0) {
      console.log('No data to display');
      return;
    }

    const container = networkRef.current;
    if (!container) {
      console.error('Container ref not found');
      return;
    }

    console.log('Initializing network with', data.nodes.length, 'nodes and', data.edges.length, 'edges');

    try {
      // Color mapping for entity types
      const entityColors = {
        'CONCEPT': '#97c2fc',
        'FORMULA': '#fb7e81',
        'EXAMPLE': '#7be141',
        'APPLICATION': '#ffa807',
        'SUBTOPIC': '#c2c2f0'
      };

      const nodes = data.nodes.map(node => ({
        id: node.id,
        label: node.label,
        color: {
          background: entityColors[node.group] || '#f0f2f5',
          border: '#cfcfcf',
          highlight: {
            background: entityColors[node.group] || '#f0f2f5',
            border: '#667eea'
          }
        },
        font: { size: 12, color: '#102030' },
        shape: 'box',
        margin: 8,
        borderWidth: 1,
        title: node.title || node.label
      }));

      const edges = data.edges.map(edge => ({
        from: edge.from,
        to: edge.to,
        label: edge.label || '',
        arrows: { to: { enabled: true, scaleFactor: 0.8 } },
        color: { color: '#bfc9d6', highlight: '#667eea' },
        width: 2,
        font: { size: 10, align: 'middle' },
        smooth: { type: 'cubicBezier', forceDirection: 'vertical' }
      }));

      const networkData = { nodes, edges };

      const options = {
        autoResize: false,
        layout: {
          hierarchical: {
            enabled: true,
            direction: 'UD',
            sortMethod: 'directed',
            nodeSpacing: 180,
            levelSeparation: 150,
            treeSpacing: 220
          }
        },
        physics: { enabled: false },
        interaction: {
          hover: true,
          navigationButtons: true,
          keyboard: true,
          zoomView: true,
          dragView: true
        },
        nodes: {
          shapeProperties: { borderRadius: 8 },
          shadow: { enabled: true, size: 6, x: 2, y: 2, color: 'rgba(0,0,0,0.08)' }
        }
      };

      if (network) {
        network.destroy();
      }

      const networkInstance = new Network(container, networkData, options);
      setNetwork(networkInstance);
      console.log('Network instance created');

      // Manual resize handler
      const handleResize = () => {
        if (networkInstance && container) {
          try {
            networkInstance.setSize(
              container.offsetWidth + 'px',
              container.offsetHeight + 'px'
            );
            networkInstance.fit();
          } catch (e) {
            // Ignore resize errors
          }
        }
      };

      // Set initial size and fit
      setTimeout(() => {
        handleResize();
      }, 100);

      // Add resize listener
      let resizeTimeout;
      const debouncedResize = () => {
        clearTimeout(resizeTimeout);
        resizeTimeout = setTimeout(handleResize, 250);
      };
      window.addEventListener('resize', debouncedResize);

      // Cleanup
      return () => {
        window.removeEventListener('resize', debouncedResize);
        if (networkInstance) {
          networkInstance.destroy();
        }
      };
    } catch (err) {
      console.error('Error initializing network:', err);
      setError('Failed to load visualization library');
    }
  };

  const handleBackToOverview = () => {
    navigate(`/course/${courseId}`);
  };

  if (loading) {
    return (
      <div className="topic-detail-container">
        <div className="loading">
          <div className="spinner"></div>
          <p>Loading materials for {topicName}...</p>
        </div>
      </div>
    );
  }

  if (error) {
    return (
      <div className="topic-detail-container">
        <div className="error-container">
          <h2>Unable to Load Materials</h2>
          <p className="error-message">{error}</p>
          <button onClick={handleBackToOverview} className="back-button">
            ← Back to Overview
          </button>
        </div>
      </div>
    );
  }

  return (
    <div className="topic-detail-container">
      <div className="topic-detail-header">
        <button onClick={handleBackToOverview} className="back-button">
          ← Back to Overview
        </button>
        <div className="topic-info">
          <h1>{topicName}</h1>
          <p className="course-label">{courseId}</p>
          {graphData && (
            <div className="graph-stats">
              <span className="stat">
                <strong>{graphData.node_count}</strong> concepts
              </span>
              <span className="stat">
                <strong>{graphData.edge_count}</strong> relationships
              </span>
            </div>
          )}
        </div>
      </div>

      <div className="materials-graph-container">
        {graphData && graphData.node_count > 0 ? (
          <>
            <div ref={networkRef} id="materials-network" className="network-canvas"></div>
            <div className="graph-legend">
              <h3>Legend</h3>
              <div className="legend-items">
                <div className="legend-item">
                  <span className="legend-color" style={{ backgroundColor: '#97c2fc' }}></span>
                  <span>Concept</span>
                </div>
                <div className="legend-item">
                  <span className="legend-color" style={{ backgroundColor: '#fb7e81' }}></span>
                  <span>Formula</span>
                </div>
                <div className="legend-item">
                  <span className="legend-color" style={{ backgroundColor: '#7be141' }}></span>
                  <span>Example</span>
                </div>
                <div className="legend-item">
                  <span className="legend-color" style={{ backgroundColor: '#ffa807' }}></span>
                  <span>Application</span>
                </div>
              </div>
            </div>
          </>
        ) : (
          <div className="no-materials">
            <h2>No Materials Available</h2>
            <p>Materials for this topic haven't been processed yet.</p>
            <p className="hint">Process the materials folder to see detailed content for this topic.</p>
          </div>
        )}
      </div>
    </div>
  );
};

export default TopicDetailView;
