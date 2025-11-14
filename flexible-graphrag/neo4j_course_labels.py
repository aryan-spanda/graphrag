"""
Neo4j Course Label Manager
Adds course-specific labels to Neo4j nodes for multi-course organization
"""

import logging
from typing import Optional

logger = logging.getLogger(__name__)


def add_course_labels_to_nodes(graph_store, course_label: str, graph_type: str):
    """
    Add course-specific labels to all nodes in Neo4j graph store.
    
    This enables multi-course organization where each course has separate
    Overview and Materials graphs, all within a single Neo4j instance.
    
    Example labels:
    - (:EEE_F111:Overview:PERSON) - Person in EEE-F111 course overview
    - (:EEE_F111:Materials:TECHNOLOGY) - Technology in EEE-F111 materials
    - (:CS_F211:Overview:CONCEPT) - Concept in CS-F211 course overview
    
    Args:
        graph_store: Neo4j graph store instance
        course_label: Course identifier (e.g., "EEE_F111")
        graph_type: Type of graph ("Overview" or "Materials")
    """
    if not course_label or not graph_type:
        logger.info("No course labels configured - skipping label addition")
        return
    
    try:
        logger.info(f"Adding course labels: {course_label}:{graph_type} to all nodes")
        
        # Get the Neo4j client from the graph store
        # Neo4jPropertyGraphStore uses .client not ._client
        client = getattr(graph_store, 'client', getattr(graph_store, '_client', None))
        
        # Add the course label and graph type to all nodes
        # This query adds labels without removing existing ones
        query = f"""
        MATCH (n)
        WHERE NOT n:`{course_label}` OR NOT n:`{graph_type}`
        SET n:`{course_label}`, n:`{graph_type}`
        RETURN count(n) as updated_count
        """
        
        result = graph_store.structured_query(query)
        updated_count = result[0]['updated_count'] if result else 0
        
        logger.info(f"Added labels {course_label}:{graph_type} to {updated_count} nodes")
        
        # Also add metadata properties for easier querying
        metadata_query = f"""
        MATCH (n:`{course_label}`:`{graph_type}`)
        SET n.course_id = '{course_label}', n.graph_type = '{graph_type}'
        RETURN count(n) as metadata_count
        """
        
        metadata_result = graph_store.structured_query(metadata_query)
        metadata_count = metadata_result[0]['metadata_count'] if metadata_result else 0
        
        logger.info(f"Added course metadata properties to {metadata_count} nodes")
        
        return {
            "updated_count": updated_count,
            "metadata_count": metadata_count
        }
        
    except Exception as e:
        logger.error(f"Error adding course labels: {e}")
        raise


def query_course_nodes(graph_store, course_label: str, graph_type: Optional[str] = None, node_type: Optional[str] = None):
    """
    Query nodes for a specific course and optionally filter by graph type or node type.
    
    Args:
        graph_store: Neo4j graph store instance
        course_label: Course identifier (e.g., "EEE_F111")
        graph_type: Optional graph type filter ("Overview" or "Materials")
        node_type: Optional node type filter (e.g., "PERSON", "TECHNOLOGY")
    
    Returns:
        List of matching nodes
    """
    try:
        client = graph_store._client
        
        # Build the query based on filters
        match_parts = [f"n:`{course_label}`"]
        
        if graph_type:
            match_parts.append(f"n:`{graph_type}`")
        
        if node_type:
            match_parts.append(f"n:`{node_type}`")
        
        match_clause = " AND ".join(match_parts)
        
        query = f"""
        MATCH (n)
        WHERE {match_clause}
        RETURN n
        LIMIT 100
        """
        
        results = client.query(query)
        logger.info(f"Found {len(results)} nodes for course {course_label}" + 
                   (f" graph_type={graph_type}" if graph_type else "") +
                   (f" node_type={node_type}" if node_type else ""))
        
        return results
        
    except Exception as e:
        logger.error(f"Error querying course nodes: {e}")
        raise


def get_course_statistics(graph_store, course_label: str):
    """
    Get statistics about a course's graph data.
    
    Args:
        graph_store: Neo4j graph store instance
        course_label: Course identifier (e.g., "EEE_F111")
    
    Returns:
        Dictionary with node counts, relationship counts, etc.
    """
    try:
        client = graph_store._client
        
        # Count nodes by graph type
        overview_query = f"""
        MATCH (n:`{course_label}`:`Overview`)
        RETURN count(n) as count
        """
        
        materials_query = f"""
        MATCH (n:`{course_label}`:`Materials`)
        RETURN count(n) as count
        """
        
        overview_result = client.query(overview_query)
        materials_result = client.query(materials_query)
        
        overview_count = overview_result[0]['count'] if overview_result else 0
        materials_count = materials_result[0]['count'] if materials_result else 0
        
        # Count relationships
        rel_query = f"""
        MATCH (a:`{course_label}`)-[r]-(b:`{course_label}`)
        RETURN count(r) as count
        """
        
        rel_result = client.query(rel_query)
        rel_count = rel_result[0]['count'] if rel_result else 0
        
        # Get node types distribution
        types_query = f"""
        MATCH (n:`{course_label}`)
        WITH labels(n) as node_labels
        UNWIND node_labels as label
        WITH label
        WHERE label <> '{course_label}' AND label <> 'Overview' AND label <> 'Materials'
        RETURN label, count(*) as count
        ORDER BY count DESC
        """
        
        types_result = client.query(types_query)
        
        stats = {
            "course_label": course_label,
            "overview_nodes": overview_count,
            "materials_nodes": materials_count,
            "total_nodes": overview_count + materials_count,
            "relationships": rel_count,
            "node_types": {row['label']: row['count'] for row in types_result}
        }
        
        logger.info(f"Course {course_label} statistics: {stats}")
        return stats
        
    except Exception as e:
        logger.error(f"Error getting course statistics: {e}")
        raise
