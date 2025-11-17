# AI Tutor with Neo4j Knowledge Graphs - Complete Setup Guide

This guide covers the complete setup for integrating the AI Tutor frontend with Neo4j knowledge graphs generated from course materials using Flexible GraphRAG.

## System Overview

The system consists of three main components:

1. **Flexible GraphRAG Backend** (Port 8000) - Processes course documents and serves Neo4j graph data
2. **AI Tutor Backend** (Port 8002) - Proxies requests and combines local + Neo4j courses  
3. **AI Tutor Frontend** (Port 3000) - React-based UI with interactive graph visualization

## Prerequisites

- **Python 3.11+** with virtual environment support
- **Node.js 18+** and npm
- **Neo4j 4.x** running on `bolt://localhost:7687`
  - Username: `neo4j`
  - Password: `password`
- **Weaviate** (optional, for vector embeddings) on `http://localhost:8081`
- **Google Gemini API Key** for LLM processing

## Architecture

```
Course Documents (.docx, .pdf)
    ↓
Flexible GraphRAG (Docling Parser)
    ↓
Neo4j Graph Database (Topics + Prerequisites)
    ↓
AI Tutor Backend (FastAPI Proxy)
    ↓
AI Tutor Frontend (React + vis-network)
    ↓
Interactive Knowledge Graph Visualization
```

## Installation

### 1. Flexible GraphRAG Backend Setup

```powershell
cd C:\Users\f2019\Documents\flexible-graphrag\flexible-graphrag

# Create and activate virtual environment
python -m venv graphrag
graphrag\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

#### Configure Environment

Create/edit `flexible-graphrag/.env`:

```env
# Data Source Configuration
DATA_SOURCE=filesystem
SOURCE_PATHS=["C:\\Users\\f2019\\Documents\\flexible-graphrag\\courses\\EEE-F111\\handouts"]
DOCUMENT_PARSER=docling

# Graph Database
GRAPH_DB=neo4j
ENABLE_KNOWLEDGE_GRAPH=true
KG_EXTRACTOR_TYPE=schema
GRAPH_DB_CONFIG={"url": "bolt://localhost:7687", "username": "neo4j", "password": "password"}

# Multi-Course Support
COURSE_LABEL=EEE_F111
COURSE_GRAPH_TYPE=Overview

# Schema Configuration
SCHEMA_NAME=topic_prerequisite_schema.json

# Vector Database
VECTOR_DB=weaviate
VECTOR_DB_CONFIG={"url": "http://localhost:8081", "index_name": "EEE_F111_Overview"}

# Search Database
SEARCH_DB=bm25

# LLM Configuration
LLM_PROVIDER=gemini
USE_OPENAI=false
GOOGLE_API_KEY=your-gemini-api-key-here
GEMINI_MODEL=models/gemini-2.5-flash
EMBEDDING_MODEL=models/text-embedding-004
```

#### Start the Backend

```powershell
# From flexible-graphrag directory
python main.py
```

Access at: `http://localhost:8000`

### 2. AI Tutor Backend Setup

```powershell
cd C:\Users\f2019\Documents\flexible-graphrag\ai-tutor-demo\backend

# Create and activate virtual environment
python -m venv venv
venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

#### Configure Backend

The backend is already configured to:
- Run on port 8002 (to avoid conflict with flexible-graphrag on 8000)
- Proxy Neo4j requests to `http://localhost:8000`
- Combine local JSON courses with Neo4j courses

#### Start the Backend

```powershell
# From ai-tutor-demo/backend directory
uvicorn app:app --host 0.0.0.0 --port 8002 --reload
```

Access at: `http://localhost:8002`

### 3. AI Tutor Frontend Setup

```powershell
cd C:\Users\f2019\Documents\flexible-graphrag\ai-tutor-demo\frontend

# Install dependencies
npm install

# Start development server
npm start
```

Access at: `http://localhost:3000`

## Processing Course Documents

### Step 1: Prepare Course Materials

Place your course documents in the appropriate directory:

```
courses/
  EEE-F111/
    handouts/
      handout.docx  # Main course overview document
    materials/
      topic1.pdf
      topic2.pdf
```

### Step 2: Configure Schema for Topic Extraction

Ensure `topic_prerequisite_schema.json` exists in the flexible-graphrag directory:

```json
{
  "entities": [
    {
      "label": "TOPIC",
      "description": "A main topic or concept covered in the course",
      "properties": [
        {
          "name": "name",
          "type": "STRING",
          "description": "The name or title of the topic"
        },
        {
          "name": "description",
          "type": "STRING",
          "description": "A brief description of what this topic covers"
        }
      ]
    }
  ],
  "relations": [
    {
      "label": "PREREQUISITE_FOR",
      "description": "Indicates that one topic must be learned before another",
      "source": "TOPIC",
      "target": "TOPIC",
      "properties": []
    },
    {
      "label": "RELATED_TO",
      "description": "Indicates that two topics are related or connected",
      "source": "TOPIC",
      "target": "TOPIC",
      "properties": []
    }
  ]
}
```

### Step 3: Ingest Course Documents

```powershell
# Make sure flexible-graphrag backend is running
# From flexible-graphrag directory

# Trigger document processing via API
curl -X POST "http://localhost:8000/api/ingest" -H "Content-Type: application/json"
```

Or use the web UI at `http://localhost:8000/docs` to trigger ingestion.

### Step 4: Add TOPIC Labels (if needed)

If topics aren't automatically labeled, run:

```powershell
cd C:\Users\f2019\Documents\flexible-graphrag
python add_topic_labels.py
```

### Step 5: Generate Prerequisite Relationships

Since course handouts may not explicitly state prerequisites, use LLM inference:

```powershell
cd C:\Users\f2019\Documents\flexible-graphrag
python infer_prerequisites.py
```

This script:
- Fetches all topics from Neo4j
- Uses Gemini LLM to infer logical prerequisite relationships
- Creates `PREREQUISITE_FOR` relationships in Neo4j

Example output:
```
Found 8 topics:
  1. Introduction to Hybrid and Electric vehicles
  2. Power train components
  3. Energy storage systems
  ...

✓ LLM identified 9 prerequisite relationships
✅ Created 9 prerequisite relationships!
```

## API Endpoints

### Flexible GraphRAG Backend (Port 8000)

#### Get All Neo4j Courses
```http
GET /api/neo4j-courses
```

Response:
```json
[
  {
    "id": "EEE_F111",
    "title": "EEE-F111 - Introduction to Hybrid and Electric vehicles",
    "source": "neo4j",
    "graphs": {
      "Overview": {"node_count": 8, "edge_count": 9},
      "Materials": {"node_count": 0, "edge_count": 0}
    }
  }
]
```

#### Get Course Graph Data
```http
GET /api/courses/{course_id}/neo4j-graph?graph_type=Overview
```

Response:
```json
{
  "course": "EEE_F111",
  "graph_type": "Overview",
  "node_count": 8,
  "edge_count": 9,
  "nodes": [
    {
      "id": 278,
      "label": "Introduction to Hybrid and Electric vehicles",
      "group": "__Node__",
      "properties": {...}
    }
  ],
  "edges": [
    {
      "from": 285,
      "to": 286,
      "label": "PREREQUISITE_FOR"
    }
  ]
}
```

### AI Tutor Backend (Port 8002)

#### Get All Courses (Local + Neo4j)
```http
GET /api/courses
```

#### Get Course Graph (Auto-detect source)
```http
GET /api/courses/{course_id}/graph
```

Auto-detects whether course is from Neo4j or local JSON and fetches accordingly.

## Frontend Features

### Course List View

- **Badges**: Shows whether course is from "Neo4j" (blue) or "Local" (gray)
- **Node Counts**: Displays number of nodes in Overview and Materials graphs
- **Click to View**: Click on course card to see knowledge graph

### Knowledge Graph Visualization

- **Interactive Graph**: Drag nodes, zoom, pan
- **Topic Nodes**: Displayed as circles with labels
- **Prerequisite Arrows**: Directed edges showing learning path
- **Color Coding**: Nodes colored by type (topics, subtopics, etc.)

#### Graph Navigation

- **Zoom**: Mouse wheel
- **Pan**: Click and drag background
- **Node Drag**: Click and drag individual nodes
- **Node Click**: (Future) Drill down to detailed subtopic graph

## Neo4j Database Structure

### Labels

- **Course Label**: `EEE_F111` (or your course code)
- **Graph Type**: `Overview` or `Materials`
- **Entity Type**: `TOPIC`, `SUB_TOPIC`, `FILE`, `CRITERION`, etc.

### Example Node

```cypher
(:EEE_F111:Overview:TOPIC {
  name: "Introduction to Hybrid and Electric vehicles",
  description: "Foundational concepts...",
  id: 285
})
```

### Example Relationship

```cypher
(intro:TOPIC)-[:PREREQUISITE_FOR]->(powertrain:TOPIC)
```

Query meaning: "Introduction must be learned before Power train components"

## Troubleshooting

### "System not initialized" Error

**Solution**: The backend uses lazy initialization. The first request after startup may be slow. Refresh the page if you see this error.

### No Relationships/Arrows in Graph

**Check:**
1. Did you run `infer_prerequisites.py` for this course?
2. Query Neo4j directly:
   ```cypher
   MATCH (n:EEE_F111:Overview:TOPIC)-[r:PREREQUISITE_FOR]->(m)
   RETURN count(r)
   ```
3. Check edge_count in API response: `http://localhost:8000/api/courses/EEE_F111/neo4j-graph?graph_type=Overview`

### Courses Not Appearing in Frontend

**Check:**
1. Are nodes properly labeled with course ID?
   ```cypher
   MATCH (n)
   WHERE any(label IN labels(n) WHERE label IN ['Overview', 'Materials'])
   RETURN DISTINCT labels(n), count(n)
   ```
2. Verify `/api/neo4j-courses` returns your course:
   ```powershell
   curl http://localhost:8000/api/neo4j-courses
   ```
3. Check that both Overview and Materials labels exist:
   ```cypher
   MATCH (n:YOUR_COURSE_LABEL)
   RETURN DISTINCT labels(n)
   ```

### Mixing Up Courses (Seeing Wrong Nodes)

If you see nodes from multiple courses mixed together:

**Root Cause**: Label filtering not working properly

**Check:**
1. Verify each node has exactly one course label:
   ```cypher
   MATCH (n)
   WITH n, [l IN labels(n) WHERE l <> 'Overview' AND l <> 'Materials' AND l <> 'TOPIC'] AS course_labels
   WHERE size(course_labels) <> 1
   RETURN n, labels(n)
   ```
2. Fix nodes with missing/multiple course labels:
   ```cypher
   // Remove incorrect label
   MATCH (n:WRONG_LABEL)
   REMOVE n:WRONG_LABEL
   SET n:CORRECT_LABEL
   ```

### Graph Shows Too Many Nodes

**Solution**: The API filters to show only main TOPIC nodes (not SUB_TOPIC, FILE, etc.). If you're seeing too many:
1. Check that main topics don't have `SUB_TOPIC` label
2. Verify the filter query in `main.py` lines 790-795

### LLM Quota Exceeded

**Error**: `429 You exceeded your current quota`

**Solutions**:
1. Wait for quota reset (check error message for retry time)
2. Switch to a different model in `.env`:
   ```env
   GEMINI_MODEL=models/gemini-1.5-flash
   ```
3. Use OpenAI instead:
   ```env
   LLM_PROVIDER=openai
   USE_OPENAI=true
   OPENAI_API_KEY=your-key
   ```

### Port Already in Use

**If port 8000 is taken**:
```powershell
# Find process using port
netstat -ano | findstr :8000
# Kill process
taskkill /PID <process_id> /F
```

**If port 8002 is taken**:
Change AI Tutor backend port in `app.py` and update frontend proxy in `package.json`

## Separating Multiple Courses in Neo4j

### The Label-Based Approach (Current Implementation)

**You're already set up for multiple courses!** The system uses **Neo4j labels** to separate courses in the same database instance. Each course gets unique labels:

```
Course 1: :EEE_F111:Overview:TOPIC
Course 2: :CS_F222:Overview:TOPIC
Course 3: :MATH_F101:Overview:TOPIC
```

**Advantages:**
✅ All courses in one Neo4j instance  
✅ No database switching required  
✅ Cross-course queries possible (e.g., find common topics)  
✅ Efficient and scalable to 100+ courses  
✅ Already implemented in the codebase!  

### How Courses Are Isolated

#### 1. **During Ingestion** (flexible-graphrag/.env)
```env
COURSE_LABEL=EEE_F111           # Unique identifier for this course
COURSE_GRAPH_TYPE=Overview      # Graph type (Overview/Materials)
SOURCE_PATHS=["C:\\path\\to\\EEE-F111\\handouts"]
```

When processing, every node gets labeled with `COURSE_LABEL`:
```cypher
CREATE (n:EEE_F111:Overview:TOPIC {name: "Introduction"})
```

#### 2. **During Querying** (main.py)
Queries filter by course label:
```cypher
MATCH (n:`EEE_F111`:`Overview`:TOPIC)
RETURN n
```

This ensures you only get nodes for that specific course.

#### 3. **In the Frontend**
Each course displays independently:
- Click "EEE_F111" → Shows only EEE_F111 nodes/edges
- Click "CS_F222" → Shows only CS_F222 nodes/edges

### Processing Multiple Courses

#### Step 1: Process First Course

```powershell
cd C:\Users\f2019\Documents\flexible-graphrag\flexible-graphrag

# Edit .env
# COURSE_LABEL=EEE_F111
# SOURCE_PATHS=["C:\\courses\\EEE-F111\\handouts"]

# Restart backend if running
python main.py

# Trigger ingestion
curl -X POST "http://localhost:8000/api/ingest"

# Generate prerequisites
cd ..
python infer_prerequisites.py
```

#### Step 2: Process Second Course (Same Neo4j Instance!)

```powershell
# Stop the backend (Ctrl+C)

# Edit .env - ONLY change these:
# COURSE_LABEL=CS_F222
# SOURCE_PATHS=["C:\\courses\\CS-F222\\handouts"]
# VECTOR_DB_CONFIG={"url": "http://localhost:8081", "index_name": "CS_F222_Overview"}

# Restart backend
python main.py

# Trigger ingestion (CS_F222 nodes will be created)
curl -X POST "http://localhost:8000/api/ingest"

# Generate prerequisites for CS_F222
cd ..
# First, update infer_prerequisites.py to use CS_F222
python infer_prerequisites.py
```

#### Step 3: Verify Both Courses in Neo4j

```cypher
// Check EEE_F111 nodes
MATCH (n:EEE_F111:Overview:TOPIC)
RETURN count(n)

// Check CS_F222 nodes
MATCH (n:CS_F222:Overview:TOPIC)
RETURN count(n)

// See all courses
MATCH (n)
WHERE any(label IN labels(n) WHERE label IN ['Overview', 'Materials'])
RETURN DISTINCT [l IN labels(n) WHERE l <> 'Overview' AND l <> 'Materials'][0] AS course_id
```

#### Step 4: View in Frontend

Both courses automatically appear in the course list:
- **EEE_F111** - Introduction to Hybrid and Electric vehicles (8 nodes)
- **CS_F222** - Data Structures and Algorithms (12 nodes)

### Alternative: Separate Neo4j Databases

If you prefer complete isolation (not recommended unless required):

#### Option A: Multiple Neo4j Instances
```env
# Course 1
GRAPH_DB_CONFIG={"url": "bolt://localhost:7687", "database": "course1"}

# Course 2
GRAPH_DB_CONFIG={"url": "bolt://localhost:7688", "database": "course2"}
```

**Disadvantages:**
❌ Need multiple Neo4j instances (resource intensive)  
❌ Cannot query across courses  
❌ More complex management  

#### Option B: Named Databases in Neo4j Enterprise
```env
# Course 1
GRAPH_DB_CONFIG={"url": "bolt://localhost:7687", "database": "eee_f111"}

# Course 2
GRAPH_DB_CONFIG={"url": "bolt://localhost:7687", "database": "cs_f222"}
```

**Requirements:**
- Neo4j Enterprise or Aura (not Community Edition)
- Create databases: `CREATE DATABASE eee_f111`

**Disadvantages:**
❌ Requires paid Neo4j version  
❌ Cannot query across databases  
❌ Need to modify backend to support database parameter  

### Recommended: Stick with Label-Based Separation

**The current label-based approach is best because:**

1. **Scales easily**: Handle 100+ courses in one instance
2. **Cross-course analysis**: Find topics that appear in multiple courses
3. **Simple management**: One Neo4j instance to maintain
4. **Cost effective**: No enterprise license needed
5. **Already implemented**: No code changes required!

## Advanced Configuration

### Custom Topic Extraction Schema

Modify `topic_prerequisite_schema.json` to extract:
- Additional entity types (CONCEPT, EXAMPLE, EXERCISE)
- Custom properties (difficulty_level, estimated_time)
- Additional relationship types (BUILDS_ON, APPLIES_TO)

### Filtering Graph Nodes

Edit `flexible-graphrag/main.py` line 790-795 to customize which nodes appear:

```python
# Show only main topics (current)
WHERE n:TOPIC AND NOT n:SUB_TOPIC AND NOT n:FILE

# Show topics and subtopics
WHERE (n:TOPIC OR n:SUB_TOPIC) AND NOT n:FILE

# Show everything
WHERE 1=1
```

### Custom Prerequisite Logic

Edit `infer_prerequisites.py` to:
- Use different LLM prompts
- Add domain-specific rules
- Weight relationships by confidence
- Add relationship properties (reason, confidence_score)

## Project Structure

```
flexible-graphrag/
├── flexible-graphrag/
│   ├── main.py                          # FastAPI backend (port 8000)
│   ├── config.py                        # Configuration loader
│   ├── .env                             # Environment configuration
│   ├── requirements.txt                 # Python dependencies
│   └── graphrag/                        # Core GraphRAG modules
├── ai-tutor-demo/
│   ├── backend/
│   │   ├── app.py                       # FastAPI proxy (port 8002)
│   │   └── requirements.txt             # Python dependencies
│   └── frontend/
│       ├── src/
│       │   ├── components/
│       │   │   ├── CourseList.js        # Course listing component
│       │   │   ├── KnowledgeGraph.js    # Graph visualization
│       │   │   └── CourseList.css       # Styling
│       │   └── App.js                   # Main React app
│       ├── package.json                 # Node dependencies
│       └── public/
├── courses/                             # Course materials
│   └── EEE-F111/
│       ├── handouts/                    # Overview documents
│       └── materials/                   # Detailed topic PDFs
├── topic_prerequisite_schema.json       # Entity extraction schema
├── infer_prerequisites.py               # LLM prerequisite inference
└── add_topic_labels.py                  # Label management script
```

## Key Files Modified

### `flexible-graphrag/main.py`
- **Lines 670-750**: Added `/api/neo4j-courses` endpoint
- **Lines 770-880**: Added `/api/courses/{course_id}/neo4j-graph` endpoint
- **Auto-initialization**: Both endpoints trigger system initialization

### `ai-tutor-demo/backend/app.py`
- **Port changed**: 8000 → 8002
- **Added httpx**: For async HTTP proxying
- **Modified `/api/courses`**: Fetches both local and Neo4j courses
- **Modified `/api/courses/{id}/graph`**: Auto-detects source

### `ai-tutor-demo/frontend/src/components/CourseList.js`
- **Added badges**: Neo4j (blue) / Local (gray)
- **Added node counts**: Shows Overview and Materials counts

### `ai-tutor-demo/frontend/package.json`
- **Proxy updated**: 8000 → 8002

## Quick Start Checklist

- [ ] Neo4j running on localhost:7687
- [ ] Weaviate running on localhost:8081 (optional)
- [ ] Google Gemini API key in `.env`
- [ ] Flexible GraphRAG backend started (port 8000)
- [ ] AI Tutor backend started (port 8002)
- [ ] AI Tutor frontend started (port 3000)
- [ ] Course documents in `courses/` directory
- [ ] Documents ingested via API
- [ ] TOPIC labels applied
- [ ] Prerequisites generated via `infer_prerequisites.py`
- [ ] Browser open at http://localhost:3000

## Quick Reference

### Add a New Course (Easy Way)

Use the automated script:
```powershell
python process_course.py COURSE_LABEL "C:\path\to\course\handouts"

# Examples:
python process_course.py CS_F222 "C:\courses\CS-F222\handouts"
python process_course.py MATH_F101 "C:\courses\MATH-F101\handouts"
```

The script will:
1. Update `.env` with course settings
2. Wait for backend restart
3. Trigger document ingestion
4. Monitor processing progress
5. Generate prerequisite relationships
6. Verify completion

### Add a New Course (Manual Way)

```powershell
# 1. Stop backend (Ctrl+C)

# 2. Edit .env
COURSE_LABEL=CS_F222
SOURCE_PATHS=["C:\\courses\\CS-F222\\handouts"]
VECTOR_DB_CONFIG={"url": "http://localhost:8081", "index_name": "CS_F222_Overview"}

# 3. Restart backend
cd flexible-graphrag
python main.py

# 4. Trigger ingestion (in new terminal)
curl -X POST "http://localhost:8000/api/ingest"

# 5. Wait for completion, then generate prerequisites
cd ..
# Edit infer_prerequisites.py: Change EEE_F111 to CS_F222 in queries
python infer_prerequisites.py
```

### View All Courses in Neo4j

```cypher
// Count nodes per course
MATCH (n)
WHERE any(label IN labels(n) WHERE label IN ['Overview', 'Materials'])
WITH [l IN labels(n) WHERE l <> 'Overview' AND l <> 'Materials'][0] AS course_id
RETURN course_id, count(*) as node_count
ORDER BY course_id
```

### Check Course Separation

```cypher
// Verify courses are properly isolated
MATCH (n:EEE_F111)
RETURN count(n) as eee_nodes

MATCH (n:CS_F222)
RETURN count(n) as cs_nodes

// Should NOT return any results (courses shouldn't share nodes)
MATCH (n:EEE_F111:CS_F222)
RETURN count(n)
```

### Delete a Course

```cypher
// Delete all nodes and relationships for a course
MATCH (n:COURSE_LABEL)
DETACH DELETE n

// Example:
MATCH (n:EEE_F111)
DETACH DELETE n
```

### Common API Calls

```powershell
# List all courses
curl http://localhost:8000/api/neo4j-courses

# Get specific course graph
curl "http://localhost:8000/api/courses/EEE_F111/neo4j-graph?graph_type=Overview"

# Check processing status
curl http://localhost:8000/api/processing-status/JOB_ID

# Trigger ingestion
curl -X POST http://localhost:8000/api/ingest

# Check backend health
curl http://localhost:8000/api/health
```

## Future Enhancements

### Topic Drill-Down
Click on a topic to see:
- Detailed subtopic graph from Materials PDFs
- Prerequisites within that topic
- Related concepts and examples

### Learning Progress Tracking
- Mark topics as "completed"
- Lock topics until prerequisites are finished
- Show learning path with completion status

### Multi-Graph Views
- Overview: High-level topics (current)
- Materials: Detailed subtopics per topic
- Exercises: Practice problems and solutions
- Dependencies: Cross-course prerequisites

### Enhanced Visualizations
- Timeline view of learning path
- Difficulty-based coloring
- Interactive filtering by topic type
- Graph comparison across courses

## Support and Documentation

- **Main Documentation**: `flexible-graphrag/README.md`
- **Docker Setup**: `docker/DOCKER-README.md`
- **Environment Config**: `docs/ENVIRONMENT-CONFIGURATION.md`
- **Schema Examples**: `docs/SCHEMA-EXAMPLES.md`
- **Neo4j Integration**: `flexible-graphrag/README-neo4j.md`

## License

See LICENSE file in the root directory.

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Test thoroughly
5. Submit a pull request

---

**Last Updated**: November 14, 2025  
**Version**: 1.0.0  
**Status**: Production Ready ✅
