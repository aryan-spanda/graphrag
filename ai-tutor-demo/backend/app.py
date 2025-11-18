"""
AI Tutor Backend API
FastAPI application for managing multiple courses and their knowledge graphs
"""

from fastapi import FastAPI, HTTPException, UploadFile, File, Form, Request
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field, ConfigDict
from typing import List, Optional, Dict
import json
from pathlib import Path
import os
import tempfile
# Import your generator script
from graph_generator import KnowledgeGraphGenerator
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.encoders import jsonable_encoder

app = FastAPI(title="AI Tutor API", version="1.0.0")

# Enable CORS for React frontend to communicate with backend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://localhost:5173"],  # React dev servers
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Custom exception handler to prevent UnicodeDecodeError on validation failures
@app.exception_handler(RequestValidationError)
async def custom_request_validation_exception_handler(request: Request, exc: RequestValidationError):
    """Handle validation errors gracefully without crashing on binary data"""
    # Clean up the errors by removing binary data before encoding
    errors = []
    for error in exc.errors():
        clean_error = {}
        for key, value in error.items():
            if isinstance(value, bytes):
                clean_error[key] = f"<binary data: {len(value)} bytes>"
            elif key == 'input' and isinstance(value, dict):
                # Skip the raw input dict which might contain binary data
                clean_error[key] = "<input data omitted>"
            else:
                clean_error[key] = value
        errors.append(clean_error)
    
    return JSONResponse(
        status_code=422,
        content={
            "detail": errors,
            "message": "Request validation failed. Please check that all required fields are provided.",
        },
    )

# Data directory for storing course knowledge graphs
DATA_DIR = Path(__file__).parent / "data" / "courses"
DATA_DIR.mkdir(parents=True, exist_ok=True)


# Pydantic models for API
class TopicNode(BaseModel):
    id: str
    label: str
    group: str
    description: str
    prerequisites: List[str] = []


class Edge(BaseModel):
    # Use Pydantic v2 Config
    model_config = ConfigDict(populate_by_name=True)
    
    # Allow 'from' as an alias for 'from_'
    from_: str = Field(alias='from')
    to: str
    type: str = "prerequisite"


class KnowledgeGraph(BaseModel):
    course: str
    nodes: List[TopicNode]
    edges: List[Edge]
    clusters: Optional[Dict[str, List[str]]] = None

#pydantic class definiton
class Course(BaseModel):
    id: str
    name: str
    code: str
    description: str
    handout_path: Optional[str] = None


# Helper functions
def get_course_file_path(course_id: str) -> Path:
    """Get the file path for a course's knowledge graph"""
    return DATA_DIR / f"{course_id}.json"


def load_course_graph(course_id: str) -> Optional[KnowledgeGraph]:
    """Load a course's knowledge graph from file"""
    file_path = get_course_file_path(course_id)
    if not file_path.exists():
        return None
    
    with open(file_path, 'r', encoding='utf-8') as f:
        data = json.load(f)
        # Pydantic v2 with aliasing handles this automatically
        # No manual 'from' to 'from_' conversion needed
        return KnowledgeGraph(**data)


def save_course_graph(course_id: str, graph: KnowledgeGraph):
    """Save a course's knowledge graph to file"""
    file_path = get_course_file_path(course_id)
    # FIX: Use model_dump(by_alias=True) for Pydantic v2
    data = graph.model_dump(by_alias=True)
    
    with open(file_path, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=2, ensure_ascii=False)


def list_all_courses() -> List[Dict]:
    """List all available courses"""
    courses = []
    for file_path in DATA_DIR.glob("*.json"):
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
                course_id = file_path.stem
                courses.append({
                    "id": course_id,
                    "name": data.get("course", "Unknown"),
                    "topic_count": len(data.get("nodes", []))
                })
        except Exception as e:
            print(f"Error loading {file_path}: {e}")
    return courses


# API Routes

@app.get("/")
async def root():
    """Health check endpoint"""
    return {"status": "ok", "message": "AI Tutor API is running"}


@app.get("/api/courses")
async def get_courses():
    """Get list of all available courses (both local JSON and Neo4j courses)"""
    local_courses = list_all_courses()
    
    # Try to fetch Neo4j courses from flexible-graphrag backend
    neo4j_courses = []
    try:
        import httpx
        async with httpx.AsyncClient(timeout=5.0) as client:
            response = await client.get("http://localhost:8000/api/neo4j-courses")
            if response.status_code == 200:
                data = response.json()
                neo4j_courses = data.get('courses', [])
                # Mark these as Neo4j courses
                for course in neo4j_courses:
                    course['source'] = 'neo4j'
                    course['description'] = f"Knowledge graph with {course.get('overview_nodes', 0)} overview nodes"
    except Exception as e:
        print(f"Could not fetch Neo4j courses: {e}")
    
    # Mark local courses
    for course in local_courses:
        course['source'] = 'local'
    
    # Combine both lists
    all_courses = local_courses + neo4j_courses
    return {"courses": all_courses}


@app.get("/api/courses/{course_id}")
async def get_course_details(course_id: str):
    """Get details for a specific course"""
    graph = load_course_graph(course_id)
    if not graph:
        raise HTTPException(status_code=404, detail="Course not found")
    
    # FIX: Use model_dump(by_alias=True) for Pydantic v2
    data = graph.model_dump(by_alias=True)
    return data


@app.get("/api/courses/{course_id}/graph")
async def get_course_graph(course_id: str, source: str = "auto", graph_type: str = "Overview"):
    """
    Get the knowledge graph for a course.
    
    Args:
        course_id: Course identifier (e.g., "EEE_F111" or "eee_f111_knowledge_graph")
        source: "local", "neo4j", or "auto" (default: "auto" - tries Neo4j first)
        graph_type: For Neo4j courses - "Overview" or "Materials" (default: "Overview")
    """
    # Try Neo4j first if source is neo4j or auto
    if source in ["neo4j", "auto"]:
        try:
            # Convert course_id format if needed (EEE-F111 -> EEE_F111)
            neo4j_course_id = course_id.replace('-', '_').upper()
            
            # Call the local Neo4j endpoint directly
            data = await get_neo4j_graph(neo4j_course_id, graph_type)
            
            # Transform to match expected format
            return {
                "course": data.get('course', course_id),
                "nodes": [
                    {
                        "id": node['id'],
                        "label": node['label'],
                        "group": node['group'],
                        "description": node.get('title', ''),
                        "prerequisites": []  # Will be derived from edges
                    }
                    for node in data.get('nodes', [])
                ],
                "edges": [
                    {
                        "from": edge['from'],
                        "to": edge['to'],
                        "type": edge.get('label', 'related')
                    }
                    for edge in data.get('edges', [])
                ],
                "source": "neo4j",
                "graph_type": graph_type
            }
        except Exception as e:
            print(f"Could not fetch from Neo4j: {e}")
            if source == "neo4j":
                raise HTTPException(status_code=503, detail=f"Neo4j backend unavailable: {str(e)}")
    
    # Fall back to local JSON
    graph = load_course_graph(course_id)
    if not graph:
        raise HTTPException(status_code=404, detail="Course not found")
    
    # FIX: Use model_dump(by_alias=True) for Pydantic v2
    data = graph.model_dump(by_alias=True)
    data['source'] = 'local'
    return data


@app.get("/api/courses/{course_id}/neo4j-graph")
async def get_neo4j_graph(course_id: str, graph_type: str = "Overview"):
    """
    Get graph directly from Neo4j database
    
    Args:
        course_id: Course label (e.g., "EEE_F111")
        graph_type: "Overview" or "Materials" (default: "Overview")
    """
    from neo4j import GraphDatabase
    
    NEO4J_URI = "bolt://localhost:7687"
    NEO4J_USER = "neo4j"
    NEO4J_PASSWORD = "password"
    
    try:
        driver = GraphDatabase.driver(NEO4J_URI, auth=(NEO4J_USER, NEO4J_PASSWORD))
        
        with driver.session() as session:
            # Get nodes
            result = session.run(f"""
                MATCH (n:`{course_id}`:`{graph_type}`)
                RETURN elementId(n) as id, 
                       n.name as label,
                       n.description as title,
                       labels(n) as labels
            """)
            
            nodes = []
            for record in result:
                nodes.append({
                    "id": str(record["id"]),
                    "label": record["label"] or f"Node {record['id']}",
                    "title": record["title"] or "",
                    "group": graph_type,
                    "labels": [l for l in record["labels"] if l not in [course_id, graph_type]]
                })
            
            # Get relationships
            result = session.run(f"""
                MATCH (a:`{course_id}`:`{graph_type}`)-[r]->(b:`{course_id}`:`{graph_type}`)
                RETURN elementId(a) as from, elementId(b) as to, type(r) as label
            """)
            
            edges = []
            for record in result:
                edges.append({
                    "from": str(record["from"]),
                    "to": str(record["to"]),
                    "label": record["label"].lower().replace("_", " ")
                })
        
        driver.close()
        
        return {
            "course": course_id,
            "graph_type": graph_type,
            "nodes": nodes,
            "edges": edges
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Neo4j error: {str(e)}")


@app.post("/api/courses/{course_id}")
async def create_or_update_course(course_id: str, graph: KnowledgeGraph):
    """Create or update a course's knowledge graph"""
    try:
        save_course_graph(course_id, graph)
        return {"status": "success", "message": f"Course {course_id} saved successfully"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.delete("/api/courses/{course_id}")
async def delete_course(course_id: str):
    """Delete a course"""
    file_path = get_course_file_path(course_id)
    if not file_path.exists():
        raise HTTPException(status_code=404, detail="Course not found")
    
    file_path.unlink()
    return {"status": "success", "message": f"Course {course_id} deleted"}


@app.get("/api/courses/{course_id}/topic/{topic_name}/materials")
async def get_topic_materials(course_id: str, topic_name: str):
    """
    Get detailed materials graph for a specific topic.
    Proxies to flexible-graphrag backend.
    
    Args:
        course_id: Course identifier (e.g., "EEE_F111")
        topic_name: Topic name from Overview graph (e.g., "Power train components")
    """
    print(f"\n[AI-TUTOR] GET /api/courses/{course_id}/topic/{topic_name}/materials")
    try:
        import httpx
        # Convert course_id format if needed
        neo4j_course_id = course_id.replace('-', '_').upper()
        print(f"[AI-TUTOR] Proxying to flexible-graphrag: http://localhost:8000/api/courses/{neo4j_course_id}/topic/{topic_name}/materials")
        
        async with httpx.AsyncClient(timeout=10.0) as client:
            response = await client.get(
                f"http://localhost:8000/api/courses/{neo4j_course_id}/topic/{topic_name}/materials"
            )
            print(f"[AI-TUTOR] Response status: {response.status_code}")
            if response.status_code == 200:
                data = response.json()
                print(f"[AI-TUTOR] Success: {data.get('node_count', 0)} nodes, {data.get('edge_count', 0)} edges")
                return data
            elif response.status_code == 404:
                print(f"[AI-TUTOR] Not found: No materials for topic '{topic_name}'")
                raise HTTPException(status_code=404, detail=f"No materials found for topic '{topic_name}'")
            else:
                print(f"[AI-TUTOR] Error response: {response.text}")
                raise HTTPException(status_code=response.status_code, detail=response.text)
    except httpx.HTTPError as e:
        print(f"[AI-TUTOR] HTTPError: {str(e)}")
        raise HTTPException(status_code=503, detail=f"Backend unavailable: {str(e)}")
    except Exception as e:
        print(f"[AI-TUTOR] Exception: {type(e).__name__}: {str(e)}")
        import traceback
        print(f"[AI-TUTOR] Traceback: {traceback.format_exc()}")
        raise HTTPException(status_code=500, detail=f"Error fetching materials: {str(e)}")


@app.get("/api/courses/{course_id}/topics/{topic_id}")
async def get_topic_details(course_id: str, topic_id: str):
    """Get details for a specific topic including prerequisites and learning path"""
    graph = load_course_graph(course_id)
    if not graph:
        raise HTTPException(status_code=404, detail="Course not found")
    
    # Find the topic
    topic = next((t for t in graph.nodes if t.id == topic_id), None)
    if not topic:
        raise HTTPException(status_code=404, detail="Topic not found")
    
    # Calculate learning path (BFS to get all prerequisites)
    learning_path = []
    visited = set()
    
    def get_path(tid):
        if tid in visited:
            return
        visited.add(tid)
        
        # Get prerequisites first
        t = next((node for node in graph.nodes if node.id == tid), None)
        if t:
            for prereq in t.prerequisites:
                get_path(prereq)
            learning_path.append(tid)
    
    get_path(topic_id)
    
    return {
        "topic": topic,
        "learning_path": learning_path,
        "prerequisite_topics": [
            next((t for t in graph.nodes if t.id == pid), None)
            for pid in topic.prerequisites
        ]
    }


@app.post("/api/practice/start")
async def start_practice_session(course_id: str, topic_id: str):
    """Start a practice session for a topic"""
    graph = load_course_graph(course_id)
    if not graph:
        raise HTTPException(status_code=404, detail="Course not found")
    
    topic = next((t for t in graph.nodes if t.id == topic_id), None)
    if not topic:
        raise HTTPException(status_code=404, detail="Topic not found")
    
    return {
        "status": "ready",
        "course_id": course_id,
        "topic_id": topic_id,
        "topic_name": topic.label,
        "message": "Practice session ready to start"
    }


@app.post("/api/courses/generate")
async def generate_course_graph(
    request: Request
):
    """
    Generate a knowledge graph from an uploaded handout using AI.
    """
    # Debug: print the raw request details
    print(f"DEBUG: Content-Type: {request.headers.get('content-type')}")
    print(f"DEBUG: Headers: {dict(request.headers)}")
    
    # Try to parse form data
    try:
        form = await request.form()
        print(f"DEBUG: Form keys: {list(form.keys())}")
        
        file = form.get("file")
        course_name = form.get("course_name")
        course_id = form.get("course_id")
        
        print(f"DEBUG: file type: {type(file)}, file: {file}")
        print(f"DEBUG: course_name: {course_name}, course_id: {course_id}")
        
        if not file:
            raise HTTPException(status_code=422, detail="File is required")
        if not course_name:
            raise HTTPException(status_code=422, detail="Course name is required")
        if not course_id:
            raise HTTPException(status_code=422, detail="Course ID is required")
    except Exception as e:
        print(f"DEBUG: Error parsing form: {e}")
        raise HTTPException(status_code=422, detail=f"Error parsing request: {str(e)}")
    if get_course_file_path(course_id).exists():
        raise HTTPException(
            status_code=400, 
            detail=f"Course '{course_id}' already exists. Please use a different ID or delete the existing course first."
        )
    
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise HTTPException(
            status_code=500,
            detail="Gemini API key not configured. Please set GEMINI_API_KEY environment variable."
        )
    
    temp_dir = Path(tempfile.gettempdir())
    temp_path = temp_dir / f"upload_{course_id}_{file.filename}"
    
    try:
        content = await file.read()
        with open(temp_path, "wb") as f:
            f.write(content)
        
        generator = KnowledgeGraphGenerator(api_key)
        
        graph_data = generator.generate_from_handout(
            handout_path=str(temp_path),
            course_name=course_name,
            course_id=course_id
        )
        
        # Debug: Print sample edge to see what keys it has
        if 'edges' in graph_data and graph_data['edges']:
            print(f"DEBUG: First edge keys: {list(graph_data['edges'][0].keys())}")
            print(f"DEBUG: First edge: {graph_data['edges'][0]}")
        
        # Validate the graph data
        validated_graph = KnowledgeGraph(**graph_data)
        
        # Pass the validated graph object to save_graph
        save_course_graph(course_id, validated_graph)
        
        return {
            "message": "Knowledge graph generated successfully",
            "course_id": course_id,
            "course_name": course_name,
            "topics_found": len(graph_data.get('nodes', [])),
            "prerequisites_found": len(graph_data.get('edges', [])),
            "clusters": list(graph_data.get('clusters', {}).keys()),
            # FIX: Use model_dump(by_alias=True) for Pydantic v2
            "graph": validated_graph.model_dump(by_alias=True)
        }
    
    except Exception as e:
        if get_course_file_path(course_id).exists():
            get_course_file_path(course_id).unlink()
        
        raise HTTPException(
            status_code=500,
            detail=f"Failed to generate knowledge graph: {str(e)}"
        )
    
    finally:
        if temp_path.exists():
            temp_path.unlink()


class ChatRequest(BaseModel):
    course_id: str
    message: str
    conversation_history: Optional[List[Dict[str, str]]] = []

@app.post("/api/chat")
async def chat_with_course(request: ChatRequest):
    """
    Chat with course using Neo4j knowledge graph (Overview + Materials)
    Queries the complete graph and uses LLM to generate answers
    """
    try:
        import httpx
        
        print(f"[CHAT] Received question for {request.course_id}: {request.message}")
        
        # Map course_id to course_label format (e.g., "EEE-F111" -> "EEE_F111")
        course_label = request.course_id.replace("-", "_")
        
        # Forward to flexible-graphrag backend for query processing
        async with httpx.AsyncClient(timeout=60.0) as client:
            response = await client.post(
                "http://localhost:8000/api/query",
                json={
                    "query": request.message,
                    "query_type": "qa",
                    "top_k": 5,
                    "course_label": course_label,
                    "course_graph_type": "Materials"  # Query materials graph
                }
            )
            
            if response.status_code == 200:
                data = response.json()
                answer = data.get("answer", "I couldn't find an answer in the course materials.")
                
                print(f"[CHAT] Answer generated: {answer[:100]}...")
                
                return {
                    "success": True,
                    "answer": answer,
                    "course_id": request.course_id
                }
            else:
                print(f"[CHAT] Error from flexible-graphrag: {response.status_code}")
                raise HTTPException(
                    status_code=500,
                    detail="Failed to get response from knowledge graph"
                )
                
    except httpx.TimeoutException:
        print("[CHAT] Timeout waiting for response")
        raise HTTPException(
            status_code=504,
            detail="Request timeout - the question might be too complex"
        )
    except Exception as e:
        print(f"[CHAT] Error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app:app", host="0.0.0.0", port=8002, reload=True)
