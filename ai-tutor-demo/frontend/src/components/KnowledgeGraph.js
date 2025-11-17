import React, { useState, useEffect, useRef, useCallback } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import axios from 'axios';
import { Network } from 'vis-network';
import CourseChat from './CourseChat';
import './KnowledgeGraph.css';

function KnowledgeGraph() {
  const { courseId } = useParams();
  const navigate = useNavigate();
  const networkContainer = useRef(null);
  const [graphData, setGraphData] = useState(null);
  const [selectedTopic, setSelectedTopic] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [activeTab, setActiveTab] = useState('graph');
  const networkInstance = useRef(null);
  const hasRendered = useRef(false);

  const fetchGraph = useCallback(async () => {
    try {
      setLoading(true);
      const response = await axios.get(`/api/courses/${courseId}/graph`);
      setGraphData(response.data);
      setLoading(false);
      hasRendered.current = false; // Reset render flag when new data arrives
    } catch (err) {
      setError('Failed to load course graph');
      setLoading(false);
    }
  }, [courseId]);

  useEffect(() => {
    fetchGraph();
  }, [fetchGraph]);

  const renderGraph = useCallback(() => {
    // Only render once per data load
    if (!graphData || hasRendered.current) return;
    hasRendered.current = true;

    const clusterColors = {
      'Circuits': '#f9f2d9',
      'Machines': '#fbe9ef',
      'Digital': '#eaf8ef',
      'Electronics': '#fff4de'
    };

    const startingTopics = graphData.nodes
      .filter(n => !n.prerequisites || n.prerequisites.length === 0)
      .map(n => n.id);

    const nodes = graphData.nodes.map(node => {
      const isStarting = startingTopics.includes(node.id);
      return {
        id: node.id,
        label: node.label,
        color: {
          background: clusterColors[node.group] || '#f0f2f5',
          border: isStarting ? '#4a90e2' : '#cfcfcf',
          highlight: {
            background: clusterColors[node.group] || '#f0f2f5',
            border: '#667eea'
          }
        },
        font: { size: 12, color: '#102030', bold: isStarting },
        shape: 'box',
        margin: 8,
        borderWidth: isStarting ? 3 : 1,
        data: node
      };
    });

    const edges = graphData.edges.map(edge => ({
      from: edge.from,
      to: edge.to,
      arrows: { to: { enabled: true, scaleFactor: 0.8 } },
      color: { color: '#bfc9d6', highlight: '#667eea' },
      width: 2,
      smooth: { type: 'cubicBezier', forceDirection: 'vertical' }
    }));

    const data = { nodes, edges };
    const options = {
      autoResize: false, // CRITICAL: Disable auto-resize to prevent ResizeObserver errors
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

    try {
      if (networkInstance.current) {
        networkInstance.current.destroy();
      }

      const network = new Network(networkContainer.current, data, options);
      networkInstance.current = network;

      network.on('click', (params) => {
        if (params.nodes.length > 0) {
          const nodeId = params.nodes[0];
          const node = graphData.nodes.find(n => n.id === nodeId);
          if (node) {
            setSelectedTopic(node);
          }
        }
      });

      // Add double-click handler to navigate to topic detail
      network.on('doubleClick', (params) => {
        if (params.nodes.length > 0) {
          const nodeId = params.nodes[0];
          const node = graphData.nodes.find(n => n.id === nodeId);
          if (node && node.label) {
            // Navigate to topic detail view
            navigate(`/course/${courseId}/topic/${encodeURIComponent(node.label)}`);
          }
        }
      });

      // Manual resize handler (since autoResize is disabled)
      const handleResize = () => {
        if (networkInstance.current && networkContainer.current) {
          try {
            networkInstance.current.setSize(
              networkContainer.current.offsetWidth + 'px',
              networkContainer.current.offsetHeight + 'px'
            );
            networkInstance.current.fit();
          } catch (e) {
            // Ignore resize errors
          }
        }
      };

      // Set initial size
      handleResize();

      // Add resize listener with debounce
      let resizeTimeout;
      const debouncedResize = () => {
        clearTimeout(resizeTimeout);
        resizeTimeout = setTimeout(handleResize, 250);
      };
      window.addEventListener('resize', debouncedResize);

      // Cleanup
      return () => {
        window.removeEventListener('resize', debouncedResize);
        clearTimeout(resizeTimeout);
      };
    } catch (err) {
      console.error('Error rendering graph:', err);
      setError('Failed to render knowledge graph');
    }
  }, [graphData]);

  useEffect(() => {
    if (graphData && networkContainer.current && !hasRendered.current) {
      renderGraph();
    }
  }, [graphData, renderGraph]);

  const handleStartPractice = () => {
    if (selectedTopic) {
      navigate(`/practice/${courseId}/${selectedTopic.id}`);
    }
  };

  if (loading) {
    return <div className="container loading">Loading knowledge graph...</div>;
  }

  if (error) {
    return (
      <div className="container">
        <div className="error">{error}</div>
      </div>
    );
  }

  return (
    <div className="graph-container">
      <div className="graph-header">
        <button className="btn-secondary" onClick={() => navigate('/')}>
          ← Back to Courses
        </button>
        <h2>{graphData?.course}</h2>
        <div className="tabs">
          <button 
            className={`tab ${activeTab === 'graph' ? 'active' : ''}`}
            onClick={() => setActiveTab('graph')}
          >
            📊 Knowledge Graph
          </button>
          <button 
            className={`tab ${activeTab === 'chat' ? 'active' : ''}`}
            onClick={() => setActiveTab('chat')}
          >
            💬 Ask Questions
          </button>
        </div>
      </div>

      {activeTab === 'graph' ? (
        <div className="graph-content">
          <div ref={networkContainer} className="network-canvas"></div>

          <div className="sidebar">
            <div className="legend card">
              <h3>Clusters</h3>
              <div className="legend-items">
                {graphData?.clusters && Object.keys(graphData.clusters).map(cluster => (
                  <div key={cluster} className={`legend-pill pill-${cluster.toLowerCase()}`}>
                    {cluster}
                  </div>
                ))}
              </div>
              <hr />
              <div className="legend-note">
                <strong style={{color: '#4a90e2'}}>■</strong> Bold border = Starting point
              </div>
            </div>

            {selectedTopic && (
              <div className="topic-details card">
                <h3>{selectedTopic.label}</h3>
                <p className="topic-description">{selectedTopic.description}</p>

                <div className="prerequisites">
                  <h4>Prerequisites</h4>
                  {selectedTopic.prerequisites && selectedTopic.prerequisites.length > 0 ? (
                    <ul>
                      {selectedTopic.prerequisites.map(prereqId => {
                        const prereq = graphData.nodes.find(n => n.id === prereqId);
                        return prereq ? <li key={prereqId}>{prereq.label}</li> : null;
                      })}
                    </ul>
                  ) : (
                    <p>None - This is a foundational topic!</p>
                  )}
                </div>

                <button className="btn-primary" onClick={handleStartPractice}>
                  Start Practice Session →
                </button>
              </div>
            )}
          </div>
        </div>
      ) : (
        <div className="chat-view">
          <CourseChat courseId={courseId} />
        </div>
      )}
    </div>
  );
}

export default KnowledgeGraph;