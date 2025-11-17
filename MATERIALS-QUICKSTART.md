# Multi-Graph Feature - Quick Start Guide

## ✅ Implementation Complete!

All components are now in place for the two-level knowledge graph system:
- **Overview Graph**: High-level topics with prerequisites
- **Materials Graph**: Detailed concepts, formulas, examples per topic

## How It Works

### 1. **Frontend Navigation Flow**

```
Student clicks EEE_F111 course
    ↓
Shows Overview Graph (8 main topics)
    ↓
Student double-clicks "Power train components"
    ↓
Shows Materials Graph (detailed subtopics for that topic)
    ↓
"Back to Overview" button returns to overview
```

### 2. **Graph Separation in Neo4j**

**Overview Graph** (already processed):
```cypher
(:EEE_F111:Overview:TOPIC {name: "Power train components"})
-[:PREREQUISITE_FOR]->
(:EEE_F111:Overview:TOPIC {name: "Hybrid vehicle topology"})
```

**Materials Graph** (needs processing):
```cypher
(:EEE_F111:Materials:CONCEPT {
  name: "DC Motor Operation",
  parent_topic: "Power train components"
})
-[:DEPENDS_ON]->
(:EEE_F111:Materials:CONCEPT {
  name: "Motor Control",
  parent_topic: "Power train components"
})
```

## Processing Materials

### Step 1: Verify materials-mapping.json

Already created at: `courses/EEE-F111/materials-mapping.json`

```json
{
  "Battery energy storage system": ["BMS paper.pdf", "Ultracapacitors.pdf"],
  "Fuel cell vehicles": ["Fuel cell paper.pdf", ...],
  ...
}
```

### Step 2: Run Materials Processing Script

```powershell
cd C:\Users\f2019\Documents\flexible-graphrag
python process_materials.py EEE_F111
```

The script will:
1. Show all topics with materials
2. Ask which topics to process (all or specific)
3. For each topic:
   - Update .env with Materials settings
   - Ask you to restart backend
   - Trigger processing
   - Wait for completion
   - Link materials to topic

### Step 3: Test the Feature

1. **Start all services**:
   ```powershell
   # Terminal 1: Flexible GraphRAG Backend
   cd flexible-graphrag
   python main.py

   # Terminal 2: AI Tutor Backend
   cd ai-tutor-demo/backend
   uvicorn app:app --port 8002 --reload

   # Terminal 3: Frontend
   cd ai-tutor-demo/frontend
   npm start
   ```

2. **Open browser**: http://localhost:3000

3. **Navigate**:
   - Click on EEE_F111 course
   - See overview graph with 8 topics
   - **Double-click** on any topic
   - See materials graph (if processed)

## API Endpoints

### Get Overview Graph
```http
GET /api/courses/EEE_F111/graph?graph_type=Overview
```

### Get Topic Materials
```http
GET /api/courses/EEE_F111/topic/Power%20train%20components/materials
```

Response:
```json
{
  "course": "EEE_F111",
  "topic": "Power train components",
  "nodes": [
    {"id": 1, "label": "DC Motor", "group": "CONCEPT", ...},
    {"id": 2, "label": "Motor Control", "group": "CONCEPT", ...}
  ],
  "edges": [
    {"from": 1, "to": 2, "label": "DEPENDS_ON"}
  ],
  "node_count": 15,
  "edge_count": 12
}
```

## File Changes Summary

### Backend (flexible-graphrag)
- ✅ `main.py`: Added `/api/courses/{course_id}/topic/{topic_name}/materials` endpoint
- ✅ `material_detail_schema.json`: Schema for extracting detailed content

### Backend (ai-tutor)
- ✅ `app.py`: Added proxy endpoint for topic materials

### Frontend
- ✅ `App.js`: Added route for `/course/:courseId/topic/:topicName`
- ✅ `KnowledgeGraph.js`: Added double-click handler
- ✅ `TopicDetailView.js`: New component for materials view
- ✅ `TopicDetailView.css`: Styling for materials view

### Scripts
- ✅ `process_materials.py`: Automated materials processing script
- ✅ `materials-mapping.json`: Maps material files to topics

### Documentation
- ✅ `MULTI-GRAPH-DESIGN.md`: Complete architecture documentation

## Expected Behavior

### When Materials NOT Processed
Double-click on topic shows:
```
"No materials available for this topic yet.
Materials need to be processed first."
```

### When Materials Processed
Double-click on topic shows:
- Interactive graph with concepts, formulas, examples
- Color-coded by entity type
- Hierarchical layout showing dependencies
- "Back to Overview" button

## Neo4j Queries

### Check Overview Topics
```cypher
MATCH (n:EEE_F111:Overview:TOPIC)
RETURN n.name, id(n)
ORDER BY n.name
```

### Check Materials for a Topic
```cypher
MATCH (n:EEE_F111:Materials)
WHERE n.parent_topic = "Power train components"
RETURN n.name, labels(n), n.parent_topic
```

### Check Topic-Materials Links
```cypher
MATCH (overview:EEE_F111:Overview:TOPIC)
OPTIONAL MATCH (material:EEE_F111:Materials)
WHERE material.parent_topic = overview.name
RETURN overview.name, count(material) as material_count
ORDER BY overview.name
```

## Troubleshooting

### "No materials found" Message
**Solution**: Process materials using `process_materials.py EEE_F111`

### Double-click Not Working
**Solution**: Ensure you're double-clicking (not single-clicking) on a topic node

### Materials Show Wrong Topic
**Issue**: `parent_topic` property not set correctly during processing
**Solution**: Check `.env` has `COURSE_GRAPH_TYPE=Materials` before processing

### Backend Not Responding
**Check**: Both backends running
```powershell
# Should see two processes
curl http://localhost:8000/api/health  # Flexible GraphRAG
curl http://localhost:8002/api/courses  # AI Tutor
```

## Next Steps

1. **Process first topic's materials**:
   ```powershell
   python process_materials.py EEE_F111
   # Choose option 2 (specific topics)
   # Select topic 1 or 2 to test
   ```

2. **Test in browser**:
   - Go to http://localhost:3000
   - Click EEE_F111
   - Double-click the processed topic
   - Should see materials graph

3. **Process remaining topics**:
   - Once confirmed working, process all topics
   - Each topic takes 1-2 minutes to process

4. **Future enhancements**:
   - Add "Completed" status tracking
   - Lock topics until prerequisites complete
   - Add search within materials
   - Export learning paths

---

**Status**: ✅ Ready to Use  
**Last Updated**: November 15, 2025
