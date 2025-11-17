# Complete Course Setup with Chatbot

This guide shows how to:
1. Create the Overview graph
2. Process ALL materials into Neo4j
3. Enable chatbot to answer questions using the graph

---

## Step 1: Create Overview Graph (Already Done ✓)

```bash
python create_overview_graph.py
```

This creates 8 main topics in Neo4j.

---

## Step 2: Process ALL Materials into Neo4j

### Option A: Process All Materials at Once (Recommended)

This processes all PDFs in `courses/EEE-F111/materials/` and creates a comprehensive knowledge graph.

```bash
cd flexible-graphrag

# Start the backend API (port 8000)
python main.py
```

In another terminal:

```bash
# Process all materials into Neo4j
curl -X POST http://localhost:8000/api/ingest-with-config \
  -H "Content-Type: application/json" \
  -d '{
    "source_paths": ["C:\\Users\\f2019\\Documents\\flexible-graphrag\\courses\\EEE-F111\\materials"],
    "weaviate_collection": "EEE_F111_Materials",
    "course_label": "EEE_F111",
    "course_graph_type": "Materials"
  }'
```

**What this does:**
- Reads all PDFs from materials folder
- Extracts entities, concepts, relationships
- Creates nodes in Neo4j with labels: `EEE_F111:Materials`
- Creates embeddings in Weaviate
- Links materials to parent Overview topics (if mapped)

### Option B: Process Materials by Topic (Step-by-Step)

If you want to process materials mapped to specific Overview topics:

```bash
cd flexible-graphrag

# 1. Map materials to topics first
python scripts/setup/llm_materials_mapper.py --course EEE_F111

# 2. Process materials by topic
python scripts/setup/process_all_materials.py --course EEE_F111
```

---

## Step 3: Enable Chatbot in AI Tutor Frontend

### Add Chat Endpoint to AI Tutor Backend

Add this to `ai-tutor-demo/backend/app.py`:

```python
# Add near the end of the file, before if __name__ == "__main__"

class ChatRequest(BaseModel):
    course_id: str
    message: str
    conversation_history: Optional[List[Dict[str, str]]] = []

@app.post("/api/chat")
async def chat_with_course(request: ChatRequest):
    """
    Chat with course materials using Neo4j knowledge graph
    """
    try:
        import httpx
        
        # Forward to flexible-graphrag backend for query processing
        async with httpx.AsyncClient(timeout=60.0) as client:
            response = await client.post(
                "http://localhost:8000/api/query",
                json={
                    "query": request.message,
                    "query_type": "qa",
                    "top_k": 5
                }
            )
            
            if response.status_code == 200:
                data = response.json()
                return {
                    "success": True,
                    "answer": data.get("answer", "I couldn't find an answer."),
                    "course_id": request.course_id
                }
            else:
                raise HTTPException(
                    status_code=500,
                    detail="Failed to get response from knowledge graph"
                )
                
    except Exception as e:
        logger.error(f"Chat error: {e}")
        raise HTTPException(status_code=500, detail=str(e))
```

### Create Chat Component in Frontend

Create `ai-tutor-demo/frontend/src/components/CourseChat.js`:

```javascript
import React, { useState } from 'react';
import axios from 'axios';
import './CourseChat.css';

function CourseChat({ courseId }) {
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState('');
  const [loading, setLoading] = useState(false);

  const sendMessage = async () => {
    if (!input.trim()) return;

    const userMessage = { role: 'user', content: input };
    setMessages([...messages, userMessage]);
    setInput('');
    setLoading(true);

    try {
      const response = await axios.post('/api/chat', {
        course_id: courseId,
        message: input,
        conversation_history: messages
      });

      const botMessage = { 
        role: 'assistant', 
        content: response.data.answer 
      };
      setMessages([...messages, userMessage, botMessage]);
    } catch (error) {
      console.error('Chat error:', error);
      const errorMessage = { 
        role: 'assistant', 
        content: 'Sorry, I encountered an error. Please try again.' 
      };
      setMessages([...messages, userMessage, errorMessage]);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="course-chat">
      <div className="chat-header">
        <h3>💬 Ask Questions About {courseId}</h3>
      </div>
      
      <div className="chat-messages">
        {messages.length === 0 && (
          <div className="empty-state">
            <p>Ask me anything about the course materials!</p>
          </div>
        )}
        
        {messages.map((msg, idx) => (
          <div key={idx} className={`message ${msg.role}`}>
            <div className="message-content">{msg.content}</div>
          </div>
        ))}
        
        {loading && (
          <div className="message assistant">
            <div className="message-content typing">Thinking...</div>
          </div>
        )}
      </div>
      
      <div className="chat-input">
        <input
          type="text"
          value={input}
          onChange={(e) => setInput(e.target.value)}
          onKeyPress={(e) => e.key === 'Enter' && sendMessage()}
          placeholder="Ask a question..."
          disabled={loading}
        />
        <button onClick={sendMessage} disabled={loading || !input.trim()}>
          Send
        </button>
      </div>
    </div>
  );
}

export default CourseChat;
```

### Add CSS Styling

Create `ai-tutor-demo/frontend/src/components/CourseChat.css`:

```css
.course-chat {
  display: flex;
  flex-direction: column;
  height: 500px;
  border: 1px solid #ddd;
  border-radius: 8px;
  background: white;
}

.chat-header {
  padding: 16px;
  border-bottom: 1px solid #ddd;
  background: #f8f9fa;
}

.chat-header h3 {
  margin: 0;
  font-size: 18px;
}

.chat-messages {
  flex: 1;
  overflow-y: auto;
  padding: 16px;
}

.empty-state {
  text-align: center;
  color: #999;
  margin-top: 50px;
}

.message {
  margin-bottom: 12px;
  display: flex;
}

.message.user {
  justify-content: flex-end;
}

.message.assistant {
  justify-content: flex-start;
}

.message-content {
  max-width: 70%;
  padding: 12px 16px;
  border-radius: 8px;
  word-wrap: break-word;
}

.message.user .message-content {
  background: #007bff;
  color: white;
}

.message.assistant .message-content {
  background: #f1f3f4;
  color: #333;
}

.message-content.typing {
  font-style: italic;
  opacity: 0.7;
}

.chat-input {
  display: flex;
  padding: 16px;
  border-top: 1px solid #ddd;
  gap: 8px;
}

.chat-input input {
  flex: 1;
  padding: 10px;
  border: 1px solid #ddd;
  border-radius: 4px;
  font-size: 14px;
}

.chat-input button {
  padding: 10px 24px;
  background: #007bff;
  color: white;
  border: none;
  border-radius: 4px;
  cursor: pointer;
  font-size: 14px;
}

.chat-input button:disabled {
  background: #ccc;
  cursor: not-allowed;
}

.chat-input button:hover:not(:disabled) {
  background: #0056b3;
}
```

### Integrate Chat into Course Page

Update `ai-tutor-demo/frontend/src/components/KnowledgeGraph.js` to include chat:

```javascript
// Add at top
import CourseChat from './CourseChat';

// Add in the return statement, after the graph container
<div className="course-page">
  <div className="graph-section">
    {/* existing graph code */}
  </div>
  
  <div className="chat-section">
    <CourseChat courseId={courseId} />
  </div>
</div>
```

---

## Step 4: Test the Complete System

### 1. Start All Services

```bash
# Terminal 1: Flexible GraphRAG Backend (port 8000)
cd flexible-graphrag
python main.py

# Terminal 2: AI Tutor Backend (port 8002)
cd ai-tutor-demo/backend
python app.py

# Terminal 3: Frontend (port 3000)
cd ai-tutor-demo/frontend
npm start
```

### 2. Verify Materials Were Processed

```bash
# Check Neo4j for materials
python -c "from neo4j import GraphDatabase; d = GraphDatabase.driver('bolt://localhost:7687', auth=('neo4j', 'password')); s = d.session(); r = s.run('MATCH (n:EEE_F111:Materials) RETURN count(n) as c'); print(f'Materials nodes: {r.single()[\"c\"]}'); d.close()"
```

Should show: `Materials nodes: 150+` (depending on your PDFs)

### 3. Test Chatbot

1. Go to `http://localhost:3000`
2. Click on "EEE_F111" course
3. See the chat interface on the right
4. Ask questions like:
   - "What is a fuel cell?"
   - "Explain battery management systems"
   - "What are the types of hybrid vehicles?"

The chatbot will query the Neo4j knowledge graph and return answers based on your course materials!

---

## How It Works

```
User Question
    ↓
AI Tutor Frontend (port 3000)
    ↓
POST /api/chat
    ↓
AI Tutor Backend (port 8002)
    ↓
POST /api/query (forward to)
    ↓
Flexible GraphRAG Backend (port 8000)
    ↓
Neo4j Graph Query + Vector Search
    ↓
LLM generates answer
    ↓
Return to user
```

---

## Troubleshooting

### No answers from chatbot?

1. **Check materials were processed:**
   ```bash
   curl http://localhost:8000/api/status
   ```

2. **Verify Weaviate is running:**
   ```bash
   curl http://localhost:8081/v1/meta
   ```

3. **Test direct query:**
   ```bash
   curl -X POST http://localhost:8000/api/query \
     -H "Content-Type: application/json" \
     -d '{"query": "What is a fuel cell?", "query_type": "qa", "top_k": 5}'
   ```

### Backend errors?

Check `flexible-graphrag/.env`:
- `GOOGLE_API_KEY` is set
- `GRAPH_DB_CONFIG` points to correct Neo4j
- `VECTOR_DB_CONFIG` points to correct Weaviate

---

## Summary

✅ **Overview Graph**: Main 8 topics from handout  
✅ **Materials Graph**: Detailed entities from all PDFs  
✅ **Chatbot**: Ask questions, get answers from graph  
✅ **Two-level navigation**: Overview → Click topic → See materials → Chat about it

**Complete workflow achieved! 🎉**
