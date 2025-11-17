# Multi-Graph Architecture for Course Learning Paths

## Overview

This system creates **two-level knowledge graphs** for each course:
1. **Overview Graph**: High-level topics from handouts (10-15 nodes)
2. **Materials Graph**: Detailed content from PDFs per topic (20-30 nodes each)

## Architecture

### Data Flow

```
Course Folder Structure:
├── handouts/
│   └── overview.docx          → Process → :EEE_F111:Overview:TOPIC (8 nodes)
└── materials/
    ├── powertrain.pdf         → Process → :EEE_F111:Materials:TOPIC:Powertrain
    ├── battery.pdf            → Process → :EEE_F111:Materials:TOPIC:Battery
    └── fuel-cell.pdf          → Process → :EEE_F111:Materials:TOPIC:FuelCell
```

### Neo4j Label Strategy

#### Overview Graph
```cypher
(:EEE_F111:Overview:TOPIC {
  name: "Power train components",
  description: "...",
  material_topic: "Powertrain"  // Links to materials
})
```

#### Materials Graph (Per Topic)
```cypher
(:EEE_F111:Materials:TOPIC:Powertrain {
  name: "DC Motor Operation",
  description: "...",
  parent_topic: "Power train components"
})
```

### Relationship Structure

#### Prerequisites (Overview Level)
```cypher
(intro:Overview:TOPIC)-[:PREREQUISITE_FOR]->(powertrain:Overview:TOPIC)
```

#### Topic-to-Materials Link
```cypher
(overview:Overview:TOPIC)-[:HAS_MATERIALS]->(materials:Materials:TOPIC)
```

#### Subtopic Dependencies (Materials Level)
```cypher
(basics:Materials:TOPIC)-[:LEADS_TO]->(advanced:Materials:TOPIC)
```

## Processing Workflow

### Step 1: Process Handouts (Overview Graph)

```bash
# Configure .env
COURSE_LABEL=EEE_F111
COURSE_GRAPH_TYPE=Overview
SOURCE_PATHS=["courses/EEE-F111/handouts"]
SCHEMA_NAME=topic_prerequisite_schema.json

# Process
python flexible-graphrag/main.py
# Trigger ingestion via API
python infer_prerequisites.py
```

**Result**: 8 main topics with prerequisites

### Step 2: Process Materials (Per-Topic Graphs)

For each material file, we need to:
1. Identify which overview topic it belongs to
2. Process with Materials label + Topic sublabel
3. Create subtopic nodes and relationships

```bash
# Configure .env for materials
COURSE_LABEL=EEE_F111
COURSE_GRAPH_TYPE=Materials
SOURCE_PATHS=["courses/EEE-F111/materials"]
MATERIAL_TOPIC=Powertrain  # Which overview topic this belongs to
SCHEMA_NAME=material_detail_schema.json

# Process
python flexible-graphrag/main.py
```

**Result**: Detailed subtopics for that specific topic

### Step 3: Link Overview to Materials

```python
# After processing all materials, create links
link_query = """
MATCH (overview:EEE_F111:Overview:TOPIC)
MATCH (material:EEE_F111:Materials:TOPIC)
WHERE material.parent_topic = overview.name
MERGE (overview)-[:HAS_MATERIALS]->(material)
"""
```

## Frontend Implementation

### Course List View
```
┌─────────────────────────────────────┐
│ EEE-F111: Hybrid Electric Vehicles  │
│ [Neo4j] 8 overview topics           │
│ Click to view →                     │
└─────────────────────────────────────┘
```

### Overview Graph View (Default)
```
                    [Introduction]
                           ↓
          ┌────────────────┴────────────────┐
          ↓                                  ↓
  [Power train components]        [Energy storage systems]
          ↓                                  ↓
          └────────────────┬────────────────┘
                           ↓
              [Power electronics and Motor control]
```

**User Action**: Click on "Power train components"

### Materials Graph View (Drill-Down)
```
URL: /course/EEE_F111/topic/Powertrain

   [Power train components] ← Overview topic (breadcrumb)
              ↓
    ┌─────────┴──────────┐
    ↓                     ↓
[DC Motors]         [AC Motors]
    ↓                     ↓
[Motor Control]     [Inverter Design]
    ↓                     ↓
    └──────────┬──────────┘
               ↓
    [Full System Integration]
```

## Implementation Plan

### Phase 1: Schema Design ✅

Create two schemas:

1. **topic_prerequisite_schema.json** (Overview - exists)
   - Entities: TOPIC
   - Relations: PREREQUISITE_FOR

2. **material_detail_schema.json** (Materials - need to create)
   - Entities: CONCEPT, SUBTOPIC, EXAMPLE, FORMULA
   - Relations: PART_OF, DEPENDS_ON, APPLIES_TO

### Phase 2: Processing Pipeline

Update `process_course.py` to:
1. Process handouts first (Overview graph)
2. Generate prerequisites (LLM inference)
3. Process materials folder (one file at a time or all together)
4. Link materials to overview topics
5. Generate subtopic relationships

### Phase 3: API Enhancement

Add new endpoint in `flexible-graphrag/main.py`:
```python
@app.get("/api/courses/{course_id}/topic/{topic_name}/materials")
async def get_topic_materials(course_id: str, topic_name: str):
    """
    Get detailed materials graph for a specific topic.
    Returns nodes and edges for subtopics under this main topic.
    """
```

### Phase 4: Frontend Drill-Down

Update `ai-tutor-demo/frontend`:

1. **Modify KnowledgeGraph.js**:
   - Add click handler on topic nodes
   - Navigate to `/course/{id}/topic/{topicName}`

2. **Create TopicDetailView.js**:
   - Fetch materials graph via new API
   - Display detailed subtopic graph
   - Add "Back to Overview" button

3. **Update routing**:
   ```javascript
   <Route path="/course/:courseId/topic/:topicName" component={TopicDetailView} />
   ```

## File Naming Convention for Materials

To automatically map materials to overview topics:

### Option 1: Prefix-based
```
materials/
├── powertrain_dc-motors.pdf           → Powertrain topic
├── powertrain_ac-motors.pdf           → Powertrain topic
├── battery_lithium-ion.pdf            → Battery topic
└── fuelcell_hydrogen-storage.pdf     → FuelCell topic
```

### Option 2: Folder-based (Recommended)
```
materials/
├── Powertrain/
│   ├── dc-motors.pdf
│   ├── ac-motors.pdf
│   └── inverters.pdf
├── Battery/
│   ├── lithium-ion.pdf
│   └── bms.pdf
└── FuelCell/
    └── hydrogen-storage.pdf
```

### Option 3: Metadata file
```json
// materials/mapping.json
{
  "BMS paper.pdf": "Battery energy storage system",
  "Fuel cell paper.pdf": "Fuel cell vehicles",
  "Prius problem.pdf": "Hybrid vehicle topology"
}
```

## Query Examples

### Get Overview Topics Only
```cypher
MATCH (n:EEE_F111:Overview:TOPIC)
WHERE NOT n:SUB_TOPIC
RETURN n
ORDER BY n.name
```

### Get Materials for Specific Topic
```cypher
MATCH (overview:EEE_F111:Overview:TOPIC {name: "Power train components"})
MATCH (material:EEE_F111:Materials:TOPIC)
WHERE material.parent_topic = overview.name
RETURN material
```

### Get Full Learning Path
```cypher
// Get overview with prerequisite chain
MATCH path = (start:EEE_F111:Overview:TOPIC)
WHERE NOT exists((s)-[:PREREQUISITE_FOR]->(start))
MATCH (start)-[:PREREQUISITE_FOR*]->(end)
RETURN path

// Then for each topic, get materials
MATCH (topic:EEE_F111:Overview:TOPIC)
OPTIONAL MATCH (topic)-[:HAS_MATERIALS]->(material:Materials)
RETURN topic, collect(material) as materials
```

## Advantages of This Approach

1. **Scalable**: Clear separation between overview and details
2. **Fast Loading**: Overview graph loads quickly (8-10 nodes)
3. **On-Demand Details**: Materials only loaded when needed
4. **Flexible**: Can add more granularity levels if needed
5. **Reusable**: Same pattern works for all courses

## Next Steps

1. Create `material_detail_schema.json`
2. Update `process_course.py` to handle both handouts and materials
3. Implement material-to-topic mapping logic
4. Add new API endpoint for topic materials
5. Update frontend with drill-down navigation
6. Test with EEE_F111 course

---

**Status**: Design Complete - Ready for Implementation
**Last Updated**: November 15, 2025
