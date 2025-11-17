# Course Knowledge Graph System - README

## Overview

This system creates **hierarchical knowledge graphs** for course materials with two levels:
1. **Overview Graph** - Main topics with prerequisite relationships (from handout)
2. **Materials Graph** - Detailed subtopics for each main topic (from course materials)

## Architecture

```
Course Structure
├── Handout (e.g., syllabus, table of contents)
│   └── Extracted → TOPIC nodes with PREREQUISITE_FOR relationships
│
└── Materials (e.g., PDFs, lecture notes)
    └── Extracted → SUBTOPIC nodes with HAS_SUBTOPIC relationships to TOPICs

Neo4j Graph Database
├── Course Labels (e.g., EEE_F111, CS101, PHY201)
│   ├── Overview label → Main topics only
│   └── Materials label → Detailed subtopics
│
└── Relationships
    ├── PREREQUISITE_FOR (between TOPICs)
    └── HAS_SUBTOPIC (TOPIC → SUBTOPIC)
```

## How It Works

### 1. Overview Graph (Course-Level Topics)

**Data Source:** Course handout/syllabus  
**Labels:** `<COURSE_ID>:Overview:TOPIC`  
**Properties:**
- `name`: Topic name
- `chapter`: Chapter number from handout
- `order`: Sequential order
- `course_id`: Course identifier
- `node_type`: "TOPIC"

**Relationships:** `PREREQUISITE_FOR`
- Sequential prerequisites (Chapter 1 → Chapter 2 → Chapter 3...)
- Cross-chapter prerequisites (Foundational topics → Advanced topics)

**Example:**
```cypher
// Overview graph for EEE_F111
MATCH (n:EEE_F111:Overview:TOPIC)
RETURN n

// Result: 8 main topics
- Introduction to Hybrid and Electric vehicles (Chapter 1)
- Power train components (Chapter 2)
- Principles of Electric Machines (Chapter 3)
...
```

### 2. Materials Graph (Topic-Level Details)

**Data Source:** Course material PDFs (per topic)  
**Labels:** `<COURSE_ID>:Materials:SUBTOPIC`  
**Properties:**
- `name`: Subtopic/concept name
- `parent_topic`: Which main topic it belongs to
- `course_id`: Course identifier
- `node_type`: "SUBTOPIC"
- Entity-specific properties (e.g., `formula`, `example`, etc.)

**Relationships:**
- `HAS_SUBTOPIC`: TOPIC → SUBTOPIC (links to parent)
- Domain relationships: `DEPENDS_ON`, `USES_FORMULA`, `DEMONSTRATED_BY`, etc.

**Example:**
```cypher
// Materials graph for "Power train components" topic
MATCH (t:EEE_F111:Overview:TOPIC {name: "Power train components"})
MATCH (t)-[:HAS_SUBTOPIC]->(s:EEE_F111:Materials:SUBTOPIC)
RETURN s

// Result: Detailed subtopics
- DC Motors
- AC Motors  
- Motor Control Systems
- Power Inverters
...
```

## Course-Specific Graph Isolation

### Why Course Labels?

With **1000+ courses**, you need to query only the specific course graph without mixing data. We use **Neo4j multi-labeling**:

```cypher
// Each node has multiple labels:
(:EEE_F111:Overview:TOPIC)
(:CS101:Overview:TOPIC)
(:PHY201:Materials:SUBTOPIC)
```

### Querying Course-Specific Graphs

#### Get Overview for Specific Course
```cypher
// Only EEE_F111 overview topics
MATCH (n:EEE_F111:Overview:TOPIC)
OPTIONAL MATCH (n)-[r:PREREQUISITE_FOR]->(m:EEE_F111:Overview:TOPIC)
RETURN n, r, m
```

#### Get Materials for Specific Topic
```cypher
// Only "Power train components" materials from EEE_F111
MATCH (n:EEE_F111:Materials)
WHERE n.parent_topic = "Power train components"
OPTIONAL MATCH (n)-[r]->(m:EEE_F111:Materials)
WHERE m.parent_topic = "Power train components"
RETURN n, r, m
```

#### List All Courses
```cypher
// Find all unique course labels
MATCH (n)
WHERE any(label IN labels(n) WHERE label <> 'Overview' AND label <> 'Materials' AND label <> 'TOPIC' AND label <> 'SUBTOPIC')
WITH DISTINCT [l IN labels(n) WHERE l <> 'Overview' AND l <> 'Materials' AND l <> 'TOPIC' AND l <> 'SUBTOPIC'][0] as course_label
RETURN course_label
```

### API Endpoints (Backend Isolation)

The flexible-graphrag backend uses course labels to isolate queries:

**1. List Courses**
```
GET /api/neo4j-courses
→ Returns all courses with their overview/materials node counts
```

**2. Get Course Overview Graph**
```
GET /api/courses/{course_id}/neo4j-graph
→ Returns only TOPIC nodes with PREREQUISITE_FOR relationships for that course
→ Example: /api/courses/EEE_F111/neo4j-graph
```

**3. Get Topic Materials Graph**
```
GET /api/courses/{course_id}/topic/{topic_name}/materials
→ Returns only SUBTOPIC nodes for that specific topic
→ Example: /api/courses/EEE_F111/topic/Power%20train%20components/materials
```

## Step-by-Step Workflow

### Adding a New Course

#### Step 1: Prepare Course Structure
```
courses/
  <COURSE_ID>/
    handouts/
      syllabus.docx          # Table of contents with chapter numbers
    materials/
      topic1_materials.pdf
      topic2_materials.pdf
      ...
```

#### Step 2: Ingest Handout (Overview Graph)
```powershell
# Configure .env
DATA_SOURCE=filesystem
SOURCE_PATHS=["C:\\path\\to\\courses\\<COURSE_ID>\\handouts\\syllabus.docx"]
COURSE_LABEL=<COURSE_ID>
COURSE_GRAPH_TYPE=Overview
SCHEMA_NAME=topic_prerequisite_schema.json

# Start flexible-graphrag backend
cd flexible-graphrag
python main.py

# Processing happens automatically on startup
# Creates generic entity nodes from handout
```

#### Step 3: Restructure Overview Graph
```powershell
# Extract topics and create true prerequisite relationships
python restructure_graph.py <COURSE_ID> "C:\path\to\handouts\syllabus.docx"

# This script:
# 1. Parses handout table to extract chapters and topics
# 2. Adds chapter numbers and order to nodes
# 3. Creates PREREQUISITE_FOR relationships based on chapter sequence
# 4. Adds foundational knowledge prerequisites (intro → advanced)
```

**Result:** Clean overview graph with 8-10 main topics and prerequisite arrows.

#### Step 4: Ingest Materials (Per Topic)
```powershell
# For each main topic, process its materials

# Configure .env for materials
DATA_SOURCE=filesystem
SOURCE_PATHS=["C:\\path\\to\\materials\\<topic_name>.pdf"]
COURSE_LABEL=<COURSE_ID>
COURSE_GRAPH_TYPE=Materials
SCHEMA_NAME=material_detail_schema.json

# Set parent topic in config or pass as parameter
# Restart main.py to process

# This creates SUBTOPIC nodes with parent_topic property
```

#### Step 5: Link Materials to Topics
```powershell
# Create HAS_SUBTOPIC relationships
python link_materials_to_topics.py <COURSE_ID>

# This connects TOPIC nodes to their SUBTOPIC nodes
```

### Viewing in Frontend

**1. Course List Page**
- Shows all courses from `/api/courses`
- Includes both local JSON courses and Neo4j courses
- Neo4j courses show `overview_nodes` and `materials_nodes` counts

**2. Course Overview Page** (`/course/:courseId`)
- Fetches: `GET /api/courses/{courseId}/neo4j-graph`
- Displays: Main topics with prerequisite arrows
- Uses: `KnowledgeGraph.js` component with vis-network
- Shows: 8-10 TOPIC nodes in hierarchical layout

**3. Topic Detail Page** (`/course/:courseId/topic/:topicName`)
- Fetches: `GET /api/courses/{courseId}/topic/{topicName}/materials`
- Displays: Detailed subtopics for that specific topic
- Uses: `TopicDetailView.js` component with vis-network
- Shows: SUBTOPIC nodes with their relationships (formulas, examples, etc.)

**Navigation Flow:**
```
Course List
   ↓ (click EEE_F111)
Course Overview (8 topics)
   ↓ (double-click "Power train components")
Topic Materials (detailed subtopics for power train)
```

## Schema Files

### topic_prerequisite_schema.json (Overview)
```json
{
  "entities": [
    {
      "label": "TOPIC",
      "description": "Main course topic or chapter",
      "properties": ["name", "description"]
    }
  ],
  "relations": [
    {
      "label": "PREREQUISITE_FOR",
      "description": "One topic must be learned before another",
      "source": "TOPIC",
      "target": "TOPIC"
    }
  ]
}
```

### material_detail_schema.json (Materials)
```json
{
  "entities": [
    {
      "label": "CONCEPT",
      "properties": ["name", "description", "parent_topic"]
    },
    {
      "label": "FORMULA",
      "properties": ["name", "equation", "variables"]
    },
    {
      "label": "EXAMPLE",
      "properties": ["name", "description", "solution_approach"]
    }
  ],
  "relations": [
    {"label": "DEPENDS_ON", "source": "CONCEPT", "target": "CONCEPT"},
    {"label": "USES_FORMULA", "source": "CONCEPT", "target": "FORMULA"}
  ]
}
```

## Key Scripts

### `restructure_graph.py`
**Purpose:** Convert generic entity nodes to structured TOPIC nodes with true prerequisites  
**Usage:** `python restructure_graph.py <COURSE_ID> <HANDOUT_PATH>`  
**What it does:**
1. Parses handout document (table/TOC) to extract chapters and topics
2. Assigns chapter numbers and order to TOPIC nodes
3. Creates sequential PREREQUISITE_FOR relationships (Chapter 1→2→3...)
4. Adds cross-chapter prerequisites (foundational → advanced)

**Dynamic:** Works with any course - no hardcoding!

### `clean_neo4j.py`
**Purpose:** Delete all nodes and relationships (fresh start)  
**Usage:** `python clean_neo4j.py`

### `add_sample_materials.py` (Example)
**Purpose:** Create test SUBTOPIC nodes for a specific topic  
**Usage:** Manually run to add sample data for testing drill-down

## Configuration

### Environment Variables (.env)

```env
# Data Source
DATA_SOURCE=filesystem
SOURCE_PATHS=["C:\\path\\to\\documents"]
DOCUMENT_PARSER=docling

# Graph Database
GRAPH_DB=neo4j
ENABLE_KNOWLEDGE_GRAPH=true
KG_EXTRACTOR_TYPE=schema
GRAPH_DB_CONFIG={"url": "bolt://localhost:7687", "username": "neo4j", "password": "password"}

# Multi-Course Support
COURSE_LABEL=EEE_F111              # Course identifier
COURSE_GRAPH_TYPE=Overview         # "Overview" or "Materials"

# Schema
SCHEMA_NAME=topic_prerequisite_schema.json   # For overview
# SCHEMA_NAME=material_detail_schema.json    # For materials

# Vector Database (optional)
VECTOR_DB=weaviate
VECTOR_DB_CONFIG={"url": "http://localhost:8081", "index_name": "EEE_F111_Overview"}
```

## Benefits of This Approach

### 1. Scalability
- ✅ Handle 1000+ courses in single Neo4j database
- ✅ Course labels isolate graphs (no cross-contamination)
- ✅ Query performance: Index on course_id for fast filtering

### 2. Hierarchical Navigation
- ✅ Start with high-level overview (8-10 topics)
- ✅ Drill down into specific topic materials
- ✅ Clear learning path with prerequisite arrows

### 3. True Prerequisites (Not LLM Guessing)
- ✅ Based on document structure (chapter numbers)
- ✅ Sequential order from curriculum design
- ✅ Augmented with logical dependencies (intro → advanced)

### 4. Flexibility
- ✅ Dynamic extraction - no hardcoded topics
- ✅ Works with any document format (docx, PDF with TOC)
- ✅ Configurable schemas for different content types

## Database Queries for Course Isolation

### Count Nodes Per Course
```cypher
MATCH (n)
WHERE n.course_id IS NOT NULL
RETURN n.course_id as course, 
       count(*) as total_nodes,
       sum(CASE WHEN n:Overview THEN 1 ELSE 0 END) as overview_nodes,
       sum(CASE WHEN n:Materials THEN 1 ELSE 0 END) as materials_nodes
```

### Verify Course Isolation
```cypher
// Ensure no cross-course relationships
MATCH (a)-[r]->(b)
WHERE a.course_id <> b.course_id
RETURN count(r) as cross_course_relationships
// Should return 0
```

### Export Course Graph
```cypher
// Export all data for EEE_F111
MATCH (n:EEE_F111)
OPTIONAL MATCH (n)-[r]->(m:EEE_F111)
RETURN n, r, m
```

## Troubleshooting

### Issue: Topics not showing in frontend
**Check:**
1. Do nodes have `course_id` property? `MATCH (n:EEE_F111) RETURN n.course_id`
2. Do nodes have correct labels? `MATCH (n:EEE_F111) RETURN labels(n)`
3. Is backend querying correct course? Check `/api/neo4j-courses`

### Issue: Prerequisites look random
**Solution:** Run `restructure_graph.py` to create true prerequisite relationships based on chapter order

### Issue: Materials not showing when clicking topic
**Check:**
1. Do SUBTOPIC nodes have `parent_topic` property matching the TOPIC name?
2. Are materials labeled with correct course and Materials labels?
3. Is the topic name URL-encoded in the request?

## Future Enhancements

1. **Automated Materials Linking:** Auto-detect which materials belong to which topic based on content similarity
2. **Prerequisite Verification:** LLM validates that chapter order makes logical sense
3. **Cross-Course Prerequisites:** Link related concepts across different courses
4. **Learning Path Generation:** Suggest optimal learning sequences based on student goals
5. **Batch Processing:** Script to ingest all courses in a directory structure

---

## Quick Start Example

```powershell
# 1. Clean database
python clean_neo4j.py

# 2. Configure for overview
# Edit .env: COURSE_LABEL=EEE_F111, COURSE_GRAPH_TYPE=Overview, SOURCE_PATHS=[handout]

# 3. Ingest handout
cd flexible-graphrag
python main.py
# Wait for processing...

# 4. Restructure graph
python restructure_graph.py EEE_F111 "C:\courses\EEE-F111\handouts\Content reference.docx"

# 5. View in frontend
# Open http://localhost:3000
# Click on EEE_F111
# See 8 topics with prerequisite arrows!

# 6. Add materials (optional)
# Edit .env: COURSE_GRAPH_TYPE=Materials, SOURCE_PATHS=[materials/*.pdf]
# Set parent_topic for each material batch
# Restart main.py
```

**Result:** Clean, hierarchical knowledge graph ready for interactive learning!
