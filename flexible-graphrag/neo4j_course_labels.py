"""
Module for adding course-specific labels to Neo4j nodes for multi-course organization.

This enables 1000+ courses to coexist in a single Neo4j database with proper isolation.
Each node gets multi-label structure: <COURSE_ID>:<GRAPH_TYPE>:<ENTITY_TYPE>
Example: EEE_F111:Overview:TOPIC or EEE_F111:Materials:SUBTOPIC
"""
import logging
from typing import Optional

logger = logging.getLogger(__name__)


def add_course_labels_to_nodes(
    graph_store,
    course_label: str,
    course_graph_type: str,
    parent_topic: Optional[str] = None
) -> dict:
    """
    Add course-specific labels and properties to all entity nodes in Neo4j.
    
    Args:
        graph_store: Neo4j graph store instance
        course_label: Course identifier (e.g., "EEE_F111")
        course_graph_type: Graph type ("Overview" or "Materials")
        parent_topic: Parent topic name for Materials nodes (links to Overview topic)
    
    Returns:
        dict: Statistics about labeling operation
    """
    try:
        logger.info(f"Starting course labeling: {course_label}:{course_graph_type}")
        
        # Get Neo4j driver from graph store
        if not hasattr(graph_store, '_driver'):
            logger.error("Graph store does not have _driver attribute")
            return {"error": "No Neo4j driver available"}
        
        driver = graph_store._driver
        database = getattr(graph_store, '_database', 'neo4j')
        
        with driver.session(database=database) as session:
            # Determine entity type label based on graph type
            if course_graph_type == "Overview":
                entity_type = "TOPIC"
            elif course_graph_type == "Materials":
                entity_type = "SUBTOPIC"
            else:
                entity_type = "ENTITY"
            
            # Build Cypher query to add labels and properties
            # Only match nodes that don't already have the course label (newly created nodes)
            cypher_query = f"""
            MATCH (n:__Entity__)
            WHERE NOT '{course_label}' IN labels(n)
            SET n:{course_label}
            SET n:{course_graph_type}
            SET n:{entity_type}
            SET n.course_id = '{course_label}'
            SET n.node_type = '{entity_type}'
            """
            
            # Add parent_topic property for Materials nodes
            if course_graph_type == "Materials" and parent_topic:
                cypher_query += f"\nSET n.parent_topic = '{parent_topic}'"
            
            cypher_query += "\nRETURN count(n) as labeled_count"
            
            logger.info(f"Executing labeling query:\n{cypher_query}")
            
            result = session.run(cypher_query)
            record = result.single()
            labeled_count = record["labeled_count"] if record else 0
            
            logger.info(f"✅ Successfully labeled {labeled_count} nodes with {course_label}:{course_graph_type}:{entity_type}")
            
            # Also label relationships if needed
            rel_query = f"""
            MATCH (a)-[r]->(b)
            WHERE '{course_label}' IN labels(a) AND '{course_label}' IN labels(b)
            AND NOT EXISTS((a)-[:{course_label}_{course_graph_type}]->(b))
            SET r.course_id = '{course_label}'
            SET r.graph_type = '{course_graph_type}'
            RETURN count(r) as rel_count
            """
            
            rel_result = session.run(rel_query)
            rel_record = rel_result.single()
            rel_count = rel_record["rel_count"] if rel_record else 0
            
            logger.info(f"✅ Added course properties to {rel_count} relationships")
            
            # Filter out metadata nodes (file paths, filenames, etc.)
            filter_metadata_query = f"""
            MATCH (n:{course_label}:{course_graph_type})
            WHERE n.name CONTAINS '.pdf' 
               OR n.name CONTAINS ':\\\\' 
               OR n.name =~ '(?i).*c:.*users.*'
               OR n.name =~ '.*\\\\\\\\.*\\\\\\\\.pdf'
               OR toLower(n.name) CONTAINS 'file'
               OR toLower(n.name) CONTAINS 'document'
               OR toLower(n.name) CONTAINS 'filesystem'
               OR toLower(n.name) CONTAINS 'docling'
               OR toLower(n.name) CONTAINS 'conversion'
            DETACH DELETE n
            RETURN count(n) as deleted_count
            """
            
            filter_result = session.run(filter_metadata_query)
            filter_record = filter_result.single()
            deleted_count = filter_record["deleted_count"] if filter_record else 0
            
            if deleted_count > 0:
                logger.info(f"🗑️  Removed {deleted_count} metadata nodes (file paths, filenames)")
            
            return {
                "success": True,
                "nodes_labeled": labeled_count,
                "relationships_labeled": rel_count,
                "metadata_removed": deleted_count,
                "course_label": course_label,
                "graph_type": course_graph_type,
                "entity_type": entity_type,
                "parent_topic": parent_topic
            }
            
    except Exception as e:
        logger.error(f"Error adding course labels: {str(e)}", exc_info=True)
        return {
            "success": False,
            "error": str(e)
        }


def verify_course_labels(graph_store, course_label: str, course_graph_type: str) -> dict:
    """
    Verify that course labels were applied correctly.
    
    Args:
        graph_store: Neo4j graph store instance
        course_label: Course identifier
        course_graph_type: Graph type
    
    Returns:
        dict: Verification statistics
    """
    try:
        driver = graph_store._driver
        database = getattr(graph_store, '_database', 'neo4j')
        
        with driver.session(database=database) as session:
            # Count nodes with course labels
            count_query = f"""
            MATCH (n)
            WHERE '{course_label}' IN labels(n) AND '{course_graph_type}' IN labels(n)
            RETURN count(n) as node_count
            """
            
            result = session.run(count_query)
            record = result.single()
            node_count = record["node_count"] if record else 0
            
            logger.info(f"Verification: Found {node_count} nodes with {course_label}:{course_graph_type} labels")
            
            return {
                "success": True,
                "node_count": node_count,
                "course_label": course_label,
                "graph_type": course_graph_type
            }
            
    except Exception as e:
        logger.error(f"Error verifying course labels: {str(e)}")
        return {
            "success": False,
            "error": str(e)
        }
