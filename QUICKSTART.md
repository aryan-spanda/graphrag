# Quick Start Guide - Course Setup

## Prerequisites
- Neo4j running on `bolt://localhost:7687`
- Backend running on `http://localhost:8002`
- Frontend running on `http://localhost:3000`
- Google API key in `flexible-graphrag/.env`

## 3-Step Setup for New Course

### 1️⃣ Create Overview Graph (Main Topics)
```bash
python create_overview_graph.py
```
- Reads handout from `courses/EEE-F111/handouts/`
- Extracts 8-12 main topics using LLM
- Creates Overview graph in Neo4j
- **Result:** Overview nodes visible in frontend

### 2️⃣ Map Materials to Topics  
```bash
cd flexible-graphrag
python scripts/setup/llm_materials_mapper.py --course EEE_F111
```
- Scans PDFs in `courses/EEE-F111/materials/`
- Maps each file to Overview topics using LLM
- **Result:** `courses/EEE-F111/materials-mapping.json`

### 3️⃣ Process Materials (Create Subtopic Graphs)
```bash
cd flexible-graphrag
python scripts/setup/process_all_materials.py --course EEE-F111
```
- Processes each material per topic
- Extracts entities, creates embeddings
- Creates Materials subtopic graphs
- **Result:** Materials nodes in Neo4j linked to parent topics

---

## User Flow

1. **Home Page** → Shows list of courses
2. **Click Course** → Shows Overview graph (8-12 main topics)
3. **Double-click Topic** → Shows Materials subtopic graph for that topic
4. **Click Node** → Shows details and related materials

---

## Verify Setup

```bash
# Check if Overview graph exists
cd flexible-graphrag
python scripts/utils/verify_neo4j.py --course EEE-F111

# Check materials processing status  
python scripts/utils/check_processing_status.py --course EEE-F111
```

---

## Clean Up / Reset

```bash
# Remove only Materials graph (keep Overview)
python scripts/utils/clean_all_materials.py --course EEE-F111

# Remove everything (Overview + Materials)
python scripts/utils/clean_neo4j.py --course EEE-F111
```

---

## Folder Structure

```
courses/EEE-F111/
├── handouts/
│   └── Content reference.docx    # Course syllabus
├── materials/
│   ├── BMS paper.pdf
│   ├── Fuel cell paper.pdf
│   └── ...
├── materials-mapping.json        # Auto-generated
└── graphs/                        # Optional cache
```

---

## API Endpoints

- `GET /api/courses` - List all courses
- `GET /api/courses/{courseId}/graph` - Get Overview graph
- `GET /api/courses/{courseId}/topic/{topicName}/materials` - Get Materials graph for topic

---

## Troubleshooting

**No graphs showing?**
- Check backend logs for errors
- Verify Neo4j is running: `python scripts/utils/verify_neo4j.py`
- Check browser console for API errors

**Materials not showing for a topic?**
- Run Step 2 & 3 to process materials
- Check: `python scripts/utils/check_processing_status.py`

**Want to update Overview topics?**
- Edit handout in `courses/EEE-F111/handouts/`
- Re-run Step 1: `python create_overview_graph.py`
