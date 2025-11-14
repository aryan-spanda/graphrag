# Multi-Course Architecture Guide

## Overview

The Flexible GraphRAG system now supports managing 100+ courses with a **single Neo4j + Weaviate instance** using label-based multi-tenancy.

Each course can have two separate knowledge graphs:
- **Overview Graph**: Generated from handout/syllabus documents
- **Materials Graph**: Generated from detailed lecture materials

## Architecture

### Label-Based Organization

All nodes in Neo4j receive course-specific labels for easy filtering and querying:

```cypher
# Example node labels:
(:EEE_F111:Overview:PERSON)      # Person from EEE-F111 course overview
(:EEE_F111:Materials:TECHNOLOGY) # Technology from EEE-F111 materials
(:CS_F211:Overview:CONCEPT)      # Concept from CS-F211 course overview
```

### Weaviate Collections

Each course graph type has its own Weaviate collection:
- `EEE_F111_Overview` - Vector embeddings for EEE-F111 overview
- `EEE_F111_Materials` - Vector embeddings for EEE-F111 materials
- `CS_F211_Overview` - Vector embeddings for CS-F211 overview
- etc.

## Folder Structure

```
courses/
├── EEE-F111/
│   ├── course-config.json         # Course metadata and settings
│   ├── handouts/                  # Course structure documents
│   │   └── Content reference.docx
│   ├── materials/                 # Detailed PDFs
│   │   ├── BMS paper.pdf
│   │   ├── EHV formulae sheet.pdf
│   │   └── ...
│   └── graphs/                    # Exported graph files (optional)
├── CS-F211/
│   ├── course-config.json
│   ├── handouts/
│   ├── materials/
│   └── graphs/
└── ...
```

## Processing a Course

### Step 1: Create Course Folder Structure

```bash
mkdir -p courses/YOUR-COURSE-CODE/{handouts,materials,graphs}
```

### Step 2: Add Course Configuration

Create `courses/YOUR-COURSE-CODE/course-config.json`:

```json
{
  "course_code": "YOUR-COURSE-CODE",
  "course_name": "Your Course Name",
  "structure": {
    "handouts_path": "handouts",
    "materials_path": "materials",
    "graphs_path": "graphs"
  },
  "graph_settings": {
    "max_nodes_overview": 50,
    "max_nodes_materials": 200,
    "extraction_depth": 2,
    "exclude_entity_types": ["DOCUMENT"]
  },
  "neo4j": {
    "overview_label": "Overview",
    "materials_label": "Materials"
  },
  "weaviate": {
    "overview_collection": "YOUR_COURSE_CODE_Overview",
    "materials_collection": "YOUR_COURSE_CODE_Materials"
  }
}
```

### Step 3: Add Course Documents

Place your documents in the appropriate folders:
- `handouts/` - Course syllabus, content reference, structure documents
- `materials/` - Detailed PDFs, lecture notes, papers

### Step 4: Process Overview Graph

1. Update `.env` file:
```bash
SOURCE_PATHS=["C:\\path\\to\\courses\\YOUR-COURSE-CODE\\handouts"]
WEAVIATE_COLLECTION=YOUR_COURSE_CODE_Overview
COURSE_LABEL=YOUR_COURSE_CODE
COURSE_GRAPH_TYPE=Overview
```

2. Restart the server:
```bash
python start_server.py
```

3. Run the processor:
```bash
python process_course_api.py overview "courses/YOUR-COURSE-CODE"
```

### Step 5: Process Materials Graph

1. Update `.env` file:
```bash
SOURCE_PATHS=["C:\\path\\to\\courses\\YOUR-COURSE-CODE\\materials"]
WEAVIATE_COLLECTION=YOUR_COURSE_CODE_Materials
COURSE_LABEL=YOUR_COURSE_CODE
COURSE_GRAPH_TYPE=Materials
```

2. Restart the server:
```bash
python start_server.py
```

3. Run the processor:
```bash
python process_course_api.py materials "courses/YOUR-COURSE-CODE"
```

## Querying Course Data

### Query Overview Graph Only

```cypher
MATCH (n:EEE_F111:Overview)
RETURN n
LIMIT 50
```

### Query Materials Graph Only

```cypher
MATCH (n:EEE_F111:Materials)
RETURN n
LIMIT 50
```

### Query All Course Data

```cypher
MATCH (n:EEE_F111)
RETURN n
LIMIT 100
```

### Find Relationships Between Overview and Materials

```cypher
MATCH (overview:EEE_F111:Overview)-[r]-(materials:EEE_F111:Materials)
RETURN overview, r, materials
```

### Query Specific Entity Types

```cypher
// All topics from overview
MATCH (n:EEE_F111:Overview:TOPIC)
RETURN n

// All technologies from materials
MATCH (n:EEE_F111:Materials:TECHNOLOGY)
RETURN n
```

### Cross-Course Queries

```cypher
// Find common topics across courses
MATCH (c1:EEE_F111:Overview:TOPIC)
MATCH (c2:CS_F211:Overview:TOPIC)
WHERE c1.name = c2.name
RETURN c1.name as common_topic, c1, c2
```

## Programmatic Access

### Get Course Statistics

```python
from neo4j_course_labels import get_course_statistics
from factories import DatabaseFactory
from config import Settings, GraphDBType

# Create graph store
settings = Settings()
graph_store = DatabaseFactory.create_graph_store(
    GraphDBType.NEO4J,
    settings.graph_db_config
)

# Get statistics
stats = get_course_statistics(graph_store, "EEE_F111")
print(stats)
# Output:
# {
#   "course_label": "EEE_F111",
#   "overview_nodes": 45,
#   "materials_nodes": 187,
#   "total_nodes": 232,
#   "relationships": 456,
#   "node_types": {"TOPIC": 30, "CONCEPT": 50, "PERSON": 15, ...}
# }
```

### Query Course Nodes

```python
from neo4j_course_labels import query_course_nodes

# Get all overview nodes
overview_nodes = query_course_nodes(
    graph_store, 
    course_label="EEE_F111",
    graph_type="Overview"
)

# Get all PERSON nodes from materials
people = query_course_nodes(
    graph_store,
    course_label="EEE_F111", 
    graph_type="Materials",
    node_type="PERSON"
)
```

## Scaling Considerations

### Single Instance Capacity

A single Neo4j + Weaviate instance can handle:
- **1000+ courses** with label-based separation
- **Millions of nodes** (Neo4j community edition tested up to 10M+ nodes)
- **Concurrent access** from multiple frontends

### Performance Tips

1. **Use indexes for course labels**:
```cypher
CREATE INDEX course_label_index FOR (n:EEE_F111) ON (n.course_id)
```

2. **Query with label filters first**:
```cypher
// Good - uses label index
MATCH (n:EEE_F111:Overview) WHERE n.name CONTAINS "topic"

// Bad - scans all nodes
MATCH (n) WHERE n.course_id = "EEE_F111" AND n.name CONTAINS "topic"
```

3. **Separate Weaviate collections** for faster vector search:
- Each course has its own collection
- No cross-collection queries needed for single-course queries

### When to Scale Up

Consider multiple instances if you have:
- **Extremely large courses** (>1M nodes each)
- **Strict data isolation** requirements (regulatory)
- **Geographic distribution** needs

## Troubleshooting

### Labels Not Applied

Check the logs for course labeling:
```
Adding course labels: EEE_F111:Overview to all nodes
Added labels EEE_F111:Overview to 45 nodes
```

If labels are missing:
1. Ensure `COURSE_LABEL` and `COURSE_GRAPH_TYPE` are set in `.env`
2. Restart the server to reload configuration
3. Re-run the processing

### Weaviate Collection Conflicts

If you see collection errors:
1. Each processing run needs unique collection name
2. Use format: `{COURSE_CODE}_{GRAPH_TYPE}`
3. Verify `WEAVIATE_COLLECTION` in `.env` matches expected format

### Neo4j Memory Issues

For 100+ courses:
1. Increase Neo4j heap size in `docker-compose.yaml`:
```yaml
NEO4J_dbms_memory_heap_initial__size=2G
NEO4J_dbms_memory_heap_max__size=4G
```

2. Restart Neo4j container:
```bash
docker-compose restart neo4j
```

## Future Enhancements

1. **Automated course management UI**
   - Web interface to manage multiple courses
   - Bulk processing workflows
   - Course comparison views

2. **Cross-course analytics**
   - Find common topics across courses
   - Prerequisite chains
   - Knowledge gaps

3. **Export/Import**
   - Export course graphs as JSON
   - Import pre-built course graphs
   - Share graphs between instances

4. **Access control**
   - Role-based access to courses
   - Student/instructor views
   - Private course data
