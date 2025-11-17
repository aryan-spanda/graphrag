"""
Ingest materials for ALL topics in a course

This creates separate Materials graphs for each topic, properly labeled with parent_topic.

Usage:
    python scripts/setup/ingest_all_topic_materials.py EEE_F111
"""
import sys
import json
from pathlib import Path
import subprocess

def ingest_all_topic_materials(course_id: str):
    """
    Ingest materials for all topics in a course
    
    Args:
        course_id: Course code (e.g., "EEE_F111")
    """
    
    # Paths
    course_dir = Path(f"C:/Users/f2019/Documents/flexible-graphrag/courses/{course_id}")
    mapping_file = course_dir / "materials-mapping.json"
    
    # Validate
    if not mapping_file.exists():
        print(f"❌ Mapping file not found: {mapping_file}")
        print("   Run llm_materials_mapper.py first!")
        return False
    
    # Load mapping
    with open(mapping_file, 'r') as f:
        mapping = json.load(f)
    
    topics = list(mapping.keys())
    
    print(f"\n{'='*80}")
    print(f"INGESTING ALL TOPIC MATERIALS")
    print(f"{'='*80}\n")
    print(f"Course: {course_id}")
    print(f"Topics: {len(topics)}\n")
    
    for i, topic in enumerate(topics, 1):
        print(f"\n{'='*80}")
        print(f"TOPIC {i}/{len(topics)}: {topic}")
        print(f"{'='*80}\n")
        
        # Run ingest_topic_materials.py for this topic
        script_path = Path(__file__).parent / "ingest_topic_materials.py"
        
        result = subprocess.run(
            [sys.executable, str(script_path), course_id, topic],
            capture_output=False,  # Show output in real-time
            text=True
        )
        
        if result.returncode != 0:
            print(f"\n❌ Failed to ingest materials for topic: {topic}")
            response = input("Continue with next topic? (y/n): ")
            if response.lower() != 'y':
                return False
        else:
            print(f"\n✅ Successfully ingested materials for topic: {topic}")
    
    print(f"\n{'='*80}")
    print(f"✅ ALL TOPICS COMPLETED!")
    print(f"{'='*80}\n")
    print(f"Course: {course_id}")
    print(f"Topics processed: {len(topics)}")
    print(f"\nNext steps:")
    print(f"  1. Verify materials: python scripts/utils/check_materials.py")
    print(f"  2. Query via chatbot using mixed graph!\n")
    
    return True


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python scripts/setup/ingest_all_topic_materials.py <course_id>")
        print("Example: python scripts/setup/ingest_all_topic_materials.py EEE_F111")
        sys.exit(1)
    
    course_id = sys.argv[1]
    
    success = ingest_all_topic_materials(course_id)
    sys.exit(0 if success else 1)
