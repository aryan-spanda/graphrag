# AI Tutor - Multi-Course Knowledge Graph System

An interactive learning platform that visualizes course topics as knowledge graphs, showing prerequisites and learning paths for multiple courses.

![Knowledge Graph Visualization](https://img.shields.io/badge/Status-Working-success)

## 🎯 Overview

This system provides:
- **Dynamic Course Management**: Add courses without code changes
- **Interactive Knowledge Graphs**: Visual representation of topic dependencies  
- **Prerequisite Tracking**: Clear learning paths from foundational to advanced topics
- **Scalable Architecture**: FastAPI backend + React frontend with vis-network visualization

## 📋 Table of Contents

1. [Quick Start](#-quick-start)
2. [Architecture](#-architecture)
3. [How Knowledge Graphs Work](#-how-knowledge-graphs-work)
4. [Adding a New Course](#-adding-a-new-course)
5. [Project Structure](#-project-structure)
6. [API Documentation](#-api-documentation)
7. [Troubleshooting](#-troubleshooting)

---

## 🚀 Quick Start

### Prerequisites

- Python 3.8+ (with Anaconda recommended)
- Node.js 14+ and npm
- Git

### Installation & Running

1. **Start Backend Server**
   ```bash
   cd backend
   pip install -r requirements.txt
   python app.py
   ```
   Backend runs on `http://localhost:8000`

2. **Start Frontend Server** (in a new terminal)
   ```bash
   cd frontend
   npm install
   npm start
   ```
   Frontend runs on `http://localhost:3000`

3. **Open in Browser**
   Navigate to `http://localhost:3000` to see the course list and knowledge graphs.

---

## 🏗️ Architecture

### System Overview

```
┌─────────────────┐         HTTP/REST        ┌─────────────────┐
│                 │ ◄─────────────────────── │                 │
│  React Frontend │                          │  FastAPI Backend│
│  (Port 3000)    │ ─────────────────────► │  (Port 8000)    │
│                 │         JSON Data        │                 │
└─────────────────┘                          └─────────────────┘
        │                                             │
        │ vis-network                                 │
        │ (graph rendering)                           │
        ▼                                             ▼
┌─────────────────┐                          ┌─────────────────┐
│  Browser DOM    │                          │  JSON Files     │
│  (Interactive)  │                          │  (Data Store)   │
└─────────────────┘                          └─────────────────┘
```

### Technology Stack

**Backend:**
- **FastAPI**: Modern Python web framework for REST APIs
- **Pydantic**: Data validation and serialization
- **Uvicorn**: ASGI server for FastAPI

**Frontend:**
- **React 18**: Component-based UI framework
- **React Router**: Client-side routing
- **vis-network**: Interactive graph visualization library
- **Axios**: HTTP client for API calls
- **CRACO**: Create React App Configuration Override

**Data Storage:**
- JSON files (one per course) in `backend/data/courses/`
- No database required - simple file-based system

---

## 🧠 How Knowledge Graphs Work

### Conceptual Explanation

A **knowledge graph** is a visual representation of a course's topics and their relationships. Each topic is a **node**, and the connections between them are **edges** that represent prerequisites.

#### Key Concepts:

1. **Nodes (Topics)**
   - Each node represents a topic in the course
   - Contains: ID, label, description, cluster/category
   - Example: "Basic Elements (R, L, C)" or "KCL, KVL & Divider Rules"

2. **Edges (Prerequisites)**
   - Directed arrows showing prerequisite relationships
   - "A → B" means "You must learn A before B"
   - Example: "Basic Elements" → "KCL, KVL & Divider Rules"

3. **Clusters (Categories)**
   - Topics grouped by subject area
   - Example: Circuits, Machines, Digital, Electronics
   - Visualized with different background colors

4. **Starting Points**
   - Topics with no prerequisites (foundation topics)
   - Marked with bold blue borders
   - Where students should begin their learning journey

5. **Learning Paths**
   - Following the arrows shows the optimal learning sequence
   - Students can see what they need to learn first
   - Prevents learning advanced topics without prerequisites

#### Visual Example:

```
┌────────────────────┐
│  Basic Elements    │ ◄── Starting point (no prerequisites)
│  (R, L, C)         │
└────────────────────┘
          │
          ▼
┌────────────────────┐
│  KCL, KVL &        │ ◄── Requires Basic Elements
│  Divider Rules     │
└────────────────────┘
          │
          ├─────────────────────┐
          ▼                     ▼
┌────────────────────┐  ┌────────────────────┐
│  Mesh & Nodal      │  │  AC Voltage &      │
│  Analysis          │  │  Complex Numbers   │
└────────────────────┘  └────────────────────┘
```

### Code Implementation

#### 1. Data Structure (JSON Format)

Each course is stored as a JSON file with this structure:

```json
{
  "id": "eee_f111",
  "name": "EEE F111: Electrical Sciences",
  "nodes": [
    {
      "id": "basic_elements",
      "label": "Basic Elements (R, L, C)",
      "description": "Fundamental circuit elements...",
      "group": "Circuits",
      "prerequisites": []
    },
    {
      "id": "kcl_kvl",
      "label": "KCL, KVL & Divider Rules",
      "description": "Circuit analysis laws...",
      "group": "Circuits",
      "prerequisites": ["basic_elements"]
    }
  ],
  "edges": [
    {
      "from": "basic_elements",
      "to": "kcl_kvl",
      "type": "prerequisite"
    }
  ],
  "clusters": {
    "Circuits": ["basic_elements", "kcl_kvl"],
    "Machines": [...],
    "Digital": [...],
    "Electronics": [...]
  }
}
```

#### 2. Backend Processing (FastAPI)

**File:** `backend/app.py`

```python
# Pydantic Models for Data Validation
class TopicNode(BaseModel):
    id: str
    label: str
    description: str
    group: str
    prerequisites: List[str] = []

class Edge(BaseModel):
    from_: str = Field(..., alias='from')  # Map JSON 'from' to 'from_'
    to: str
    type: str

class KnowledgeGraph(BaseModel):
    nodes: List[TopicNode]
    edges: List[Edge]
    clusters: Dict[str, List[str]]

# API Endpoint to Get Course Graph
@app.get("/api/courses/{course_id}/graph")
async def get_course_graph(course_id: str):
    # Load JSON file
    file_path = f"data/courses/{course_id}.json"
    with open(file_path, 'r') as f:
        data = json.load(f)
    
    # Validate with Pydantic
    graph = KnowledgeGraph(**data)
    
    # Return as JSON (with alias 'from' instead of 'from_')
    return graph.model_dump(by_alias=True)
```

**How it works:**
1. Frontend requests `/api/courses/eee_f111/graph`
2. Backend reads `backend/data/courses/eee_f111.json`
3. Pydantic validates the data structure
4. Returns validated JSON to frontend

#### 3. Frontend Visualization (React + vis-network)

**File:** `frontend/src/components/KnowledgeGraph.js`

```javascript
// 1. Fetch graph data from backend
const fetchGraph = useCallback(async () => {
  const response = await axios.get(`/api/courses/${courseId}/graph`);
  setGraphData(response.data);
}, [courseId]);

// 2. Transform data for vis-network
const nodes = graphData.nodes.map(node => {
  const isStarting = node.prerequisites.length === 0;
  return {
    id: node.id,
    label: node.label,
    color: { 
      background: clusterColors[node.group],
      border: isStarting ? '#4a90e2' : '#cfcfcf'
    },
    borderWidth: isStarting ? 3 : 1,  // Bold border for starting points
    shape: 'box'
  };
});

const edges = graphData.edges.map(edge => ({
  from: edge.from,
  to: edge.to,
  arrows: { to: { enabled: true } }  // Prerequisite arrows
}));

// 3. Create interactive graph
const network = new Network(networkContainer.current, 
  { nodes, edges },
  {
    autoResize: false,  // Prevent ResizeObserver errors
    layout: {
      hierarchical: {
        direction: 'UD',  // Top-down layout
        sortMethod: 'directed'  // Follow prerequisite direction
      }
    },
    physics: { enabled: false }  // Static layout
  }
);

// 4. Handle node clicks
network.on('click', (params) => {
  if (params.nodes.length > 0) {
    const node = graphData.nodes.find(n => n.id === params.nodes[0]);
    setSelectedTopic(node);  // Show details in sidebar
  }
});
```

**How it works:**
1. Component mounts and fetches graph data via API
2. Data is transformed into vis-network format
3. Graph is rendered with hierarchical layout (top = prerequisites, bottom = advanced)
4. User clicks on nodes to see topic details and prerequisites
5. Can navigate to practice sessions for each topic

#### 4. Graph Layout Algorithm

vis-network uses the **Hierarchical Layout** algorithm:

1. **Level Assignment**: 
   - Nodes with no prerequisites get level 0 (top)
   - Each node's level = max(prerequisite levels) + 1
   - Creates clear top-to-bottom learning progression

2. **Horizontal Positioning**:
   - Nodes on same level spread horizontally
   - Minimizes edge crossings
   - Keeps related topics close together

3. **Edge Routing**:
   - Bezier curves for smooth connections
   - All arrows point downward (prerequisites → dependent topics)
   - Color-coded: gray for normal, blue when highlighted

---

## 📚 Adding a New Course

### Step-by-Step Process

#### Step 1: Create Course JSON File

Create a new file in `backend/data/courses/` with format: `{course_id}.json`

**Example:** `backend/data/courses/math_101.json`

```json
{
  "id": "math_101",
  "name": "MATH 101: Calculus I",
  "nodes": [
    {
      "id": "limits",
      "label": "Limits and Continuity",
      "description": "Understanding limits, continuity, and asymptotic behavior",
      "group": "Fundamentals",
      "prerequisites": []
    },
    {
      "id": "derivatives",
      "label": "Derivatives",
      "description": "Rate of change, differentiation rules, and applications",
      "group": "Differentiation",
      "prerequisites": ["limits"]
    },
    {
      "id": "chain_rule",
      "label": "Chain Rule",
      "description": "Composite function differentiation",
      "group": "Differentiation",
      "prerequisites": ["derivatives"]
    },
    {
      "id": "integrals",
      "label": "Integration",
      "description": "Antiderivatives and definite integrals",
      "group": "Integration",
      "prerequisites": ["derivatives"]
    }
  ],
  "edges": [
    {
      "from": "limits",
      "to": "derivatives",
      "type": "prerequisite"
    },
    {
      "from": "derivatives",
      "to": "chain_rule",
      "type": "prerequisite"
    },
    {
      "from": "derivatives",
      "to": "integrals",
      "type": "prerequisite"
    }
  ],
  "clusters": {
    "Fundamentals": ["limits"],
    "Differentiation": ["derivatives", "chain_rule"],
    "Integration": ["integrals"]
  }
}
```

#### Step 2: Understanding the Fields

**Course Metadata:**
- `id`: Unique identifier (lowercase, underscores, e.g., `math_101`)
- `name`: Display name shown in UI (e.g., "MATH 101: Calculus I")

**Nodes (Topics):**
- `id`: Unique topic identifier (lowercase, underscores)
- `label`: Display name for the topic
- `description`: Detailed explanation (shown when clicked)
- `group`: Cluster/category name for color-coding
- `prerequisites`: Array of topic IDs that must be learned first

**Edges (Relationships):**
- `from`: Source topic ID (prerequisite)
- `to`: Target topic ID (dependent topic)
- `type`: Always "prerequisite" for now

**Clusters:**
- Key = cluster name
- Value = array of topic IDs in that cluster
- Used for color-coding and organization

#### Step 3: Design Your Graph

**Best Practices:**

1. **Start with Foundation Topics**
   - Identify topics with no prerequisites
   - These are marked with blue borders as starting points

2. **Build Prerequisites Progressively**
   - Each topic should only depend on topics that come before it
   - Avoid circular dependencies (A requires B, B requires A)

3. **Group Related Topics**
   - Use clusters to organize by theme/category
   - Keeps the graph visually organized

4. **Keep Descriptions Clear**
   - Write concise, informative descriptions
   - Students see these when they click topics

#### Step 4: Validate Your JSON

Use a JSON validator to check syntax:
- [jsonlint.com](https://jsonlint.com/)
- Or use VS Code's built-in JSON validation

#### Step 5: Test the Course

1. Save the JSON file in `backend/data/courses/`
2. Restart the backend server (if running)
3. Go to `http://localhost:3000`
4. **Your new course appears automatically in the course list!**
5. Click to view the knowledge graph

### What Happens Behind the Scenes

When you add a new course JSON file:

1. **Backend Detection**
   ```python
   # backend/app.py - list_all_courses()
   courses_dir = Path("data/courses")
   for file in courses_dir.glob("*.json"):
       # Automatically discovers all JSON files
       course_id = file.stem  # e.g., "math_101"
       courses.append({
           "id": course_id,
           "name": data["name"]
       })
   ```

2. **Frontend Fetches Course List**
   ```javascript
   // CourseList.js
   useEffect(() => {
     axios.get('/api/courses')
       .then(response => setCourses(response.data));
   }, []);
   ```

3. **Course Card is Rendered**
   ```javascript
   {courses.map(course => (
     <div key={course.id} onClick={() => navigate(`/course/${course.id}`)}>
       <h3>{course.name}</h3>
     </div>
   ))}
   ```

4. **Clicking Opens Knowledge Graph**
   - Route: `/course/math_101`
   - Fetches: `/api/courses/math_101/graph`
   - Renders: Interactive graph with vis-network

**✨ No code changes required!** Just add the JSON file and it works.

---

## 📁 Project Structure

```
ai-tutor demo/
│
├── backend/                    # FastAPI Backend
│   ├── app.py                  # Main API server
│   ├── requirements.txt        # Python dependencies
│   └── data/
│       └── courses/            # Course JSON files
│           ├── eee_f111.json   # Sample: Electrical Sciences
│           └── [your_course].json
│
├── frontend/                   # React Frontend
│   ├── public/
│   │   └── index.html          # Entry HTML (error suppression)
│   ├── src/
│   │   ├── App.js              # Main app with routing
│   │   ├── components/
│   │   │   ├── CourseList.js   # Course selection page
│   │   │   ├── KnowledgeGraph.js  # Graph visualization
│   │   │   └── PracticeSession.js # Practice page (placeholder)
│   │   └── index.js            # React entry point
│   ├── package.json            # npm dependencies
│   ├── craco.config.js         # Webpack configuration override
│   └── .env                    # Environment variables
│
└── README.md                   # This file
```

### Key Files Explained

**Backend:**
- `app.py`: Defines all API endpoints, loads course data from JSON files
- `data/courses/*.json`: Course knowledge graph data

**Frontend:**
- `App.js`: React Router setup, defines all routes
- `CourseList.js`: Grid of course cards, fetches from `/api/courses`
- `KnowledgeGraph.js`: vis-network graph rendering, handles clicks and topic details
- `PracticeSession.js`: Placeholder for future AI tutor integration

**Configuration:**
- `craco.config.js`: Fixes webpack dev server issues, disables error overlay
- `.env`: Environment variables (skip preflight check)

---

## 🔌 API Documentation

### Base URL
```
http://localhost:8000/api
```

### Endpoints

#### 1. List All Courses
```http
GET /api/courses
```

**Response:**
```json
[
  {
    "id": "eee_f111",
    "name": "EEE F111: Electrical Sciences"
  }
]
```

#### 2. Get Course Details
```http
GET /api/courses/{course_id}
```

**Response:**
```json
{
  "id": "eee_f111",
  "name": "EEE F111: Electrical Sciences"
}
```

#### 3. Get Course Knowledge Graph
```http
GET /api/courses/{course_id}/graph
```

**Response:**
```json
{
  "nodes": [
    {
      "id": "basic_elements",
      "label": "Basic Elements (R, L, C)",
      "description": "...",
      "group": "Circuits",
      "prerequisites": []
    }
  ],
  "edges": [
    {
      "from": "basic_elements",
      "to": "kcl_kvl",
      "type": "prerequisite"
    }
  ],
  "clusters": {
    "Circuits": ["basic_elements", "kcl_kvl"]
  }
}
```

#### 4. Get Topic Details
```http
GET /api/courses/{course_id}/topics/{topic_id}
```

**Response:**
```json
{
  "id": "basic_elements",
  "label": "Basic Elements (R, L, C)",
  "description": "Fundamental circuit elements including resistors, inductors, and capacitors",
  "group": "Circuits",
  "prerequisites": []
}
```

#### 5. Start Practice Session
```http
POST /api/practice/start
Content-Type: application/json

{
  "course_id": "eee_f111",
  "topic_id": "basic_elements"
}
```

**Response:**
```json
{
  "session_id": "generated-session-id",
  "message": "Practice session started for topic: basic_elements"
}
```

---

## 🐛 Troubleshooting

### Backend Issues

**Problem: `ModuleNotFoundError: No module named 'fastapi'`**

Solution:
```bash
cd backend
pip install -r requirements.txt
```

**Problem: `FileNotFoundError: data/courses/...`**

Solution: Ensure you're running `python app.py` from the `backend/` directory.

**Problem: Pydantic validation errors**

Solution: Check your JSON file structure matches the schema. Use a JSON validator.

### Frontend Issues

**Problem: `npm start` fails with webpack errors**

Solution:
```bash
cd frontend
rm -rf node_modules package-lock.json
npm install
npm start
```

**Problem: ResizeObserver errors and auto-scrolling**

Solution: Already fixed with `autoResize: false` in vis-network options. Make sure you have the latest code.

**Problem: Course list is empty**

Solution: 
1. Check backend is running on port 8000
2. Check browser console for CORS errors
3. Verify JSON files exist in `backend/data/courses/`

**Problem: Graph doesn't render**

Solution:
1. Open browser DevTools (F12) → Console
2. Check for API errors
3. Verify the JSON structure is valid
4. Check that `vis-network` is installed: `npm list vis-network`

### Port Conflicts

**Problem: `Port 8000 already in use`**

Solution:
```bash
# Find process using port 8000
netstat -ano | findstr :8000

# Kill process by PID
taskkill /PID <PID> /F
```

**Problem: `Port 3000 already in use`**

Solution: Choose a different port:
```bash
# Windows PowerShell
$env:PORT=3001; npm start

# Or kill existing process
netstat -ano | findstr :3000
taskkill /PID <PID> /F
```

---

## 🔮 Future Enhancements

- [ ] **AI Tutor Integration**: Chat interface for practice sessions
- [ ] **Progress Tracking**: Save student progress and mastered topics
- [ ] **Topic Content**: Embed videos, PDFs, and interactive exercises
- [ ] **Multiple Learning Paths**: Suggest different routes through the graph
- [ ] **Collaborative Learning**: Share progress with classmates
- [ ] **Assessment System**: Quizzes and automatic grading
- [ ] **Mobile App**: React Native version
- [ ] **Database Migration**: Move from JSON files to PostgreSQL/MongoDB

---

## 📄 License

MIT License - feel free to use for educational purposes.

---

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Add your course or feature
4. Submit a pull request

---

**Happy Learning! 🎓**


