# AI Tutor - Complete Setup Guide

Interactive learning platform with multi-level knowledge graphs for courses.

## 📋 Table of Contents
- [System Architecture](#system-architecture)
- [Prerequisites](#prerequisites)
- [Installation](#installation)
- [Environment Configuration](#environment-configuration)
- [Getting Overview Graph Running](#getting-overview-graph-running)
- [Processing Materials](#processing-materials)
- [Troubleshooting](#troubleshooting)

---

## 🏗 System Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                      Frontend (React)                        │
│                   http://localhost:3000                      │
└─────────────────────┬───────────────────────────────────────┘
                      │
                      ↓
┌─────────────────────────────────────────────────────────────┐
│              Backend API (FastAPI)                           │
│               http://localhost:8002                          │
└─────────────────────┬───────────────────────────────────────┘
                      │
        ┌─────────────┴─────────────┐
        ↓                           ↓
┌────────────────┐          ┌────────────────┐
│   Neo4j DB     │          │  Weaviate DB   │
│  (Graphs)      │          │  (Vectors)     │
│  port: 7687    │          │  port: 8081    │
└────────────────┘          └────────────────┘
```

**Two-Level Graph System:**
1. **Overview Graph** - 8-12 main topics from course syllabus
2. **Materials Graph** - Detailed subtopics extracted from PDFs per topic

---

## ⚙️ Prerequisites

### Required Software
- **Python 3.10+**
- **Node.js 18+** (for React frontend)
- **Neo4j 5.x** (Graph database)
- **Weaviate** (Vector database) - Optional for materials
- **Git**

### API Keys
- **Google Gemini API Key** (for LLM operations)
  - Get it from: https://aistudio.google.com/app/apikey

---

## 📦 Installation

### 1. Clone Repository
```bash
git clone https://github.com/aryan-spanda/graphrag.git
cd graphrag
```

### 2. Install Python Dependencies
```bash
cd flexible-graphrag
pip install -r requirements.txt
```

### 3. Install Frontend Dependencies
```bash
cd ../ai-tutor-demo/frontend
npm install
```

### 4. Start Neo4j Database

**Option A: Using Docker**
```bash
cd ../../docker
docker-compose up -d neo4j
```

**Option B: Manual Installation**
- Download from: https://neo4j.com/download/
- Start Neo4j Desktop or Community Edition
- Default credentials: `neo4j/password` (or set your own)

### 5. Verify Neo4j is Running
```bash
# Should return: "connection successful"
curl http://localhost:7474
```

---

## 🔧 Environment Configuration

### Configure `flexible-graphrag/.env`

Create or edit `flexible-graphrag/.env` with these essential settings:

```bash
# ====================================================================
# LLM CONFIGURATION (Required for Overview Graph)
# ====================================================================

# Google Gemini API Key
GOOGLE_API_KEY=your-gemini-api-key-here
GEMINI_MODEL=models/gemini-2.0-flash-exp
EMBEDDING_MODEL=models/text-embedding-004

# ====================================================================
# GRAPH DATABASE (Required)
# ====================================================================

GRAPH_DB=neo4j
ENABLE_KNOWLEDGE_GRAPH=true
GRAPH_DB_CONFIG={"url": "bolt://localhost:7687", "username": "neo4j", "password": "password"}

# Multi-Course Support
COURSE_LABEL=EEE_F111
COURSE_GRAPH_TYPE=Overview

# ====================================================================
# VECTOR DATABASE (Optional - Only for Materials Processing)
# ====================================================================

VECTOR_DB=weaviate
VECTOR_DB_CONFIG={"url": "http://localhost:8081", "index_name": "EEE_F111_Materials"}

# ====================================================================
# SEARCH DATABASE (Optional - Only for Materials)
# ====================================================================

SEARCH_DB=bm25

# ====================================================================
# DATA SOURCE (For Materials Processing)
# ====================================================================

DATA_SOURCE=filesystem
DOCUMENT_PARSER=docling
DOCLING_TIMEOUT=900
KG_EXTRACTOR_TYPE=simple
```

**Important Notes:**
- Replace `your-gemini-api-key-here` with your actual Gemini API key
- Adjust Neo4j credentials if you changed defaults
- `COURSE_LABEL` should match your course ID (e.g., EEE_F111)
- Weaviate is only needed if you plan to process materials (Step 2)

---

## 🚀 Getting Overview Graph Running

Follow these steps to see the Overview graph in the frontend.

### Step 0: Prepare Course Structure

```bash
# Create course directory structure
mkdir -p courses/EEE-F111/handouts
mkdir -p courses/EEE-F111/materials

# Place your course handout/syllabus in:
# courses/EEE-F111/handouts/Content reference.docx (or .pdf)

# Place your course materials (optional, for later) in:
# courses/EEE-F111/materials/
```

### Step 1: Create Overview Graph

```bash
# From project root
python create_overview_graph.py
```

**What this does:**
1. Reads course handout from `courses/EEE-F111/handouts/`
2. Uses Gemini LLM to extract 8-12 main topics
3. Infers prerequisite relationships
4. Creates nodes in Neo4j with labels: `EEE_F111:Overview`

**Expected Output:**
```
🎓 Creating Main Topics Overview for EEE_F111

📚 Reading course handout...
✓ Extracted 4523 characters

🤖 Analyzing handout with LLM...

📋 Extracted 8 main topics:

1. Introduction to Hybrid & Electric Vehicles (xEVs)
   Prerequisites: None

2. Vehicle Powertrain Fundamentals
   Prerequisites: Introduction to Hybrid & Electric Vehicles (xEVs)

...

Proceed with creating this structure in Neo4j? (y/n): y

✅ Created 8 main topics
✅ Created 9 prerequisite relationships

🎉 Overview graph created successfully!
```

### Step 2: Start Backend Server

```bash
cd ai-tutor-demo/backend
python app.py
```

**Expected Output:**
```
INFO:     Uvicorn running on http://0.0.0.0:8002
INFO:     Application startup complete.
```

### Step 3: Start Frontend Server

```bash
# In a new terminal
cd ai-tutor-demo/frontend
npm start
```

**Expected Output:**
```
Compiled successfully!

Local:            http://localhost:3000
```

### Step 4: View Overview Graph

1. Open browser: `http://localhost:3000`
2. Click on "EEE_F111" course
3. You should see the **Overview Graph** with 8 topics and their relationships!

---

## 📚 Processing Materials (Optional - For Subtopic Graphs)

If you want detailed subtopic graphs when clicking on Overview topics:

### Step 2.1: Map Materials to Topics

```bash
cd flexible-graphrag
python scripts/setup/llm_materials_mapper.py --course EEE_F111
```

This creates `courses/EEE-F111/materials-mapping.json` mapping PDFs to topics.

### Step 2.2: Process Materials

**Important:** Start Weaviate first if using vector search:
```bash
cd docker
docker-compose up -d weaviate
```

Then process materials:
```bash
cd flexible-graphrag
python scripts/setup/process_all_materials.py --course EEE-F111
```

This creates Materials nodes in Neo4j linked to Overview topics.

### Step 2.3: View Subtopic Graphs

1. Go to `http://localhost:3000`
2. Click course → See Overview graph
3. **Double-click** on any topic
4. See detailed Materials subtopic graph for that topic!

---

## 🛠 Troubleshooting

### No graphs showing in frontend?

**Check Backend Logs:**
```bash
# In backend terminal, look for errors
# Should see: INFO: "GET /api/courses/EEE_F111/graph HTTP/1.1" 200 OK
```

**Verify Neo4j has data:**
```bash
python -c "from neo4j import GraphDatabase; d = GraphDatabase.driver('bolt://localhost:7687', auth=('neo4j', 'password')); s = d.session(); r = s.run('MATCH (n:EEE_F111:Overview) RETURN count(n) as c'); print(f'Overview nodes: {r.single()[\"c\"]}'); d.close()"
```

Should output: `Overview nodes: 8` (or similar)

**Check browser console:**
- Press F12 in browser
- Look for any red errors in Console tab
- Check Network tab for failed API calls

### Backend won't start?

**Check port conflicts:**
```powershell
# Windows
netstat -ano | findstr :8002

# If something is using port 8002, change it in:
# ai-tutor-demo/backend/app.py (last line: port=8002)
```

**Install missing dependencies:**
```bash
cd ai-tutor-demo/backend
pip install -r requirements.txt
```

### Neo4j connection fails?

**Verify Neo4j is running:**
```bash
curl http://localhost:7474
# Should return HTML page
```

**Check credentials:**
- Try logging into Neo4j Browser: `http://localhost:7474`
- Default: username=`neo4j`, password=`password`
- Update `.env` if different

### LLM/Gemini errors?

**Check API key:**
```bash
# Test API key
curl -H "Content-Type: application/json" \
  -d '{"contents":[{"parts":[{"text":"Hello"}]}]}' \
  "https://generativelanguage.googleapis.com/v1beta/models/gemini-2.0-flash-exp:generateContent?key=YOUR_API_KEY"
```

**Rate limits:**
- Free tier: 15 requests/minute
- Wait a minute and try again

### Frontend shows blank page?

**Check React is running:**
```bash
# Should see "Compiled successfully!" message
# Open http://localhost:3000 in incognito mode
```

**Clear cache:**
- Press Ctrl+Shift+R (hard refresh)
- Or clear browser cache

---

## 📖 Additional Documentation

- **Quick Reference:** See `QUICKSTART.md`
- **Detailed Workflow:** See `WORKFLOW.md`
- **Scripts Reference:** See scripts in `flexible-graphrag/scripts/`

---

## 🆘 Support

If you encounter issues:
1. Check the troubleshooting section above
2. Verify all prerequisites are installed
3. Check environment configuration in `.env`
4. Review backend logs for error messages
5. Test Neo4j connection directly

---

## ✅ Success Checklist

- [ ] Neo4j running on port 7687
- [ ] Gemini API key configured in `.env`
- [ ] Course handout placed in `courses/EEE-F111/handouts/`
- [ ] Overview graph created (Step 1)
- [ ] Backend running on port 8002
- [ ] Frontend running on port 3000
- [ ] Overview graph visible in browser

**You're ready to go! 🎉**
