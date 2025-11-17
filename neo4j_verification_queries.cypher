"""
Neo4j Verification Commands
Run these in Neo4j Browser (http://localhost:7474) or in Python
"""

# ============================================================================
# BASIC COUNTS
# ============================================================================

# Count Overview nodes
MATCH (n:EEE_F111:Overview) 
RETURN count(n) as overview_count

# Count Materials nodes
MATCH (n:EEE_F111:Materials) 
RETURN count(n) as materials_count

# Count all EEE_F111 nodes
MATCH (n:EEE_F111) 
RETURN count(n) as total_count

# ============================================================================
# VIEW NODE SAMPLES
# ============================================================================

# See first 10 Materials nodes with their properties
MATCH (n:EEE_F111:Materials) 
RETURN n.name, n.parent_topic, n.file_name, keys(n) as properties
LIMIT 10

# See all node names (to verify real content vs metadata)
MATCH (n:EEE_F111:Materials) 
RETURN DISTINCT n.name as entity_name
ORDER BY entity_name
LIMIT 50

# See nodes from a specific PDF
MATCH (n:EEE_F111:Materials) 
WHERE n.file_name CONTAINS 'Fuel cell'
RETURN n.name, n.file_name
LIMIT 20

# ============================================================================
# CHECK RELATIONSHIPS
# ============================================================================

# Count relationships between Materials nodes
MATCH (n:EEE_F111:Materials)-[r]->(m:EEE_F111:Materials)
RETURN type(r) as relationship_type, count(*) as count
ORDER BY count DESC
LIMIT 20

# See a sample relationship with nodes
MATCH (n:EEE_F111:Materials)-[r]->(m:EEE_F111:Materials)
RETURN n.name, type(r), m.name
LIMIT 10

# ============================================================================
# VIEW COMPLETE GRAPH
# ============================================================================

# See small subgraph (careful, can be large!)
MATCH (n:EEE_F111:Materials)-[r]->(m:EEE_F111:Materials)
RETURN n, r, m
LIMIT 25

# See all Overview topics
MATCH (n:EEE_F111:Overview) 
RETURN n.name, n.description
ORDER BY n.name

# ============================================================================
# CHECK SPECIFIC TOPICS
# ============================================================================

# Find nodes related to specific topic (e.g., fuel cells)
MATCH (n:EEE_F111:Materials) 
WHERE n.name =~ '(?i).*fuel.*cell.*'
RETURN n.name, n.parent_topic, n.file_name
LIMIT 20

# Find nodes related to batteries
MATCH (n:EEE_F111:Materials) 
WHERE n.name =~ '(?i).*battery.*'
RETURN n.name, n.parent_topic
LIMIT 20

# ============================================================================
# VERIFY DATA QUALITY
# ============================================================================

# Check which PDFs were processed
MATCH (n:EEE_F111:Materials)
RETURN DISTINCT n.file_name as pdf_file, count(*) as entities_extracted
ORDER BY entities_extracted DESC

# Check which parent topics have materials
MATCH (n:EEE_F111:Materials)
RETURN DISTINCT n.parent_topic as topic, count(*) as entities
ORDER BY entities DESC

# ============================================================================
# DELETE (if needed to re-ingest)
# ============================================================================

# Delete all Materials nodes (keeps Overview)
MATCH (n:EEE_F111:Materials)
DETACH DELETE n

# Delete everything for EEE_F111 course
MATCH (n:EEE_F111)
DETACH DELETE n
