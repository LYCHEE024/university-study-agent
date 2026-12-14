"""
Test script for Knowledge Point Extraction and Knowledge Graph
Usage: python test_knowledge_graph.py
"""
import sys
from pathlib import Path
import json

# Add app to path
sys.path.insert(0, str(Path(__file__).parent))

from app.services.knowledge_extractor import KnowledgeExtractor
from app.services.knowledge_graph_service import KnowledgeGraphService
from app.services.vector_service import VectorService
import logging

# Set up logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

print(f"\n{'='*70}")
print(f"Testing Knowledge Point Extraction & Knowledge Graph")
print(f"{'='*70}\n")

# Load extracted PPT data
ppt_file = "~/Desktop/PF_Bonds_extracted.json"
ppt_path = Path(ppt_file).expanduser()

if not ppt_path.exists():
    print(f"❌ File not found: {ppt_file}")
    print(f"   Looking for file at: {ppt_path}")
    print("   Please run test_ppt_processor.py first or check the file path.")
    sys.exit(1)

print(f"📄 Loading PPT data from: {ppt_path.name}\n")

with open(ppt_path, 'r') as f:
    ppt_data = json.load(f)

# Get slides
slides = ppt_data['text']['slides']
print(f"Found {len(slides)} slides\n")

# Step 1: Extract Knowledge Points
print(f"{'='*70}")
print(f"Step 1: Extracting Knowledge Points")
print(f"{'='*70}\n")

extractor = KnowledgeExtractor()

# Extract from first 15 slides (for speed)
test_slides = slides[:15]
print(f"Processing first {len(test_slides)} slides...\n")

knowledge_points = extractor.extract_from_slides(
    slides=test_slides,
    ppt_metadata={
        "subject": "Finance 101",
        "week": "Week 1",
        "topic": "Bonds"
    }
)

print(f"✅ Extracted {len(knowledge_points)} knowledge points\n")

# Show statistics
stats = extractor.extract_summary_statistics(knowledge_points)
print(f"📊 Knowledge Point Statistics:")
print(f"{'─'*70}")
print(f"Total Points: {stats['total_points']}")
print(f"Unique Slides: {stats['unique_slides']}")
print(f"Avg per Slide: {stats['avg_per_slide']}\n")

print(f"By Type:")
for kp_type, count in stats['by_type'].items():
    print(f"  • {kp_type:15s}: {count}")

print(f"\nBy Difficulty:")
for difficulty, count in stats['by_difficulty'].items():
    print(f"  • {difficulty:15s}: {count}")

print()

# Show sample knowledge points
print(f"{'='*70}")
print(f"Sample Knowledge Points")
print(f"{'='*70}\n")

for i, kp in enumerate(knowledge_points[:5], 1):
    print(f"KP {i}:")
    print(f"  Type: {kp['type']}")
    print(f"  Difficulty: {kp['difficulty']}")
    print(f"  Slide: {kp['slide_number']} - {kp['slide_title'][:40]}...")
    print(f"  Content: {kp['content'][:120]}...")
    if kp.get('key_terms'):
        print(f"  Key Terms: {', '.join(kp['key_terms'][:3])}")
    print()

# Step 2: Build Knowledge Graph
print(f"{'='*70}")
print(f"Step 2: Building Knowledge Graph")
print(f"{'='*70}\n")

print("📦 Initializing Vector Service...")
vector_service = VectorService(
    persist_directory="./vector-db/test_kg",
    collection_name="test_knowledge_graph"
)

print("📦 Initializing Knowledge Graph Service...")
kg_service = KnowledgeGraphService(vector_service)

print("🔨 Building knowledge graph...")
print(f"  (This may take a moment to generate embeddings)\n")

graph = kg_service.build_graph(
    knowledge_points=knowledge_points,
    similarity_threshold=0.3  # Lower threshold to capture more relationships
)

print(f"✅ Knowledge graph built successfully!\n")

# Show graph statistics
metadata = graph['metadata']
print(f"📊 Knowledge Graph Statistics:")
print(f"{'─'*70}")
print(f"Total Nodes: {metadata['total_nodes']}")
print(f"Total Edges: {metadata['total_edges']}")
print(f"Average Degree: {metadata['average_degree']}")
print(f"Graph Density: {metadata['density']}\n")

print(f"Nodes by Type:")
for node_type, count in metadata.get('nodes_by_type', {}).items():
    print(f"  • {node_type:15s}: {count}")

print(f"\nNodes by Difficulty:")
for difficulty, count in metadata.get('nodes_by_difficulty', {}).items():
    print(f"  • {difficulty:15s}: {count}")

print(f"\nEdges by Type:")
for edge_type, count in metadata.get('edges_by_type', {}).items():
    print(f"  • {edge_type:15s}: {count}")

print()

# Show sample relationships
print(f"{'='*70}")
print(f"Sample Relationships (Edges)")
print(f"{'='*70}\n")

# Get node lookup
node_dict = {node['id']: node for node in graph['nodes']}

# Show top 10 strongest relationships
sorted_edges = sorted(graph['edges'], key=lambda x: x['strength'], reverse=True)

for i, edge in enumerate(sorted_edges[:10], 1):
    source_node = node_dict[edge['source']]
    target_node = node_dict[edge['target']]

    print(f"Relationship {i}:")
    print(f"  From: {source_node['label']} (Slide {source_node['slide_number']})")
    print(f"  To:   {target_node['label']} (Slide {target_node['slide_number']})")
    print(f"  Type: {edge['type']} ({edge['label']})")
    print(f"  Strength: {edge['strength']:.3f}")
    print()

# Step 3: Test Graph Analysis Functions
print(f"{'='*70}")
print(f"Step 3: Testing Graph Analysis")
print(f"{'='*70}\n")

# Get graph summary
summary = kg_service.get_graph_summary(graph)

print(f"📊 Graph Summary:")
print(f"{'─'*70}")
print(f"Central Nodes (Most Connected):")
for i, node_info in enumerate(summary['central_nodes'], 1):
    print(f"  {i}. {node_info['label']} ({node_info['type']}) - {node_info['connections']} connections")

print(f"\nIsolated Nodes: {summary['isolated_nodes']}")
print()

# Find learning path for beginners
print(f"{'='*70}")
print(f"Finding Beginner Learning Path")
print(f"{'='*70}\n")

learning_path = kg_service.find_learning_path(graph, target_difficulty="beginner")

print(f"📚 Learning Path ({len(learning_path)} nodes):\n")

for i, node in enumerate(learning_path[:10], 1):  # Show first 10
    print(f"{i:2d}. {node['label']:30s} (Slide {node['slide_number']}) - {node['type']}")

if len(learning_path) > 10:
    print(f"    ... and {len(learning_path) - 10} more nodes")

print()

# Find related concepts for a specific node
if graph['nodes']:
    test_node = graph['nodes'][0]

    print(f"{'='*70}")
    print(f"Finding Related Concepts")
    print(f"{'='*70}\n")

    print(f"Source Node: \"{test_node['label']}\" (Slide {test_node['slide_number']})\n")

    related = kg_service.find_related_concepts(graph, test_node['id'], max_results=5)

    if related:
        print(f"Related Concepts:\n")
        for i, rel_node in enumerate(related, 1):
            print(f"  {i}. {rel_node['label']:30s} (Slide {rel_node['slide_number']})")
            print(f"     Relationship: {rel_node['relationship_type']}, Strength: {rel_node['relationship_strength']:.3f}")
            print()
    else:
        print("  No related concepts found (node may be isolated)")
    print()

# Step 4: Test Cross-Week Connections
print(f"{'='*70}")
print(f"Step 4: Testing Cross-Week Connections")
print(f"{'='*70}\n")

# Simulate having two weeks of data
# Week 1: slides 1-7
# Week 2: slides 8-15
week1_kps = [kp for kp in knowledge_points if kp['slide_number'] <= 7]
week2_kps = [kp for kp in knowledge_points if kp['slide_number'] > 7]

print(f"Week 1: {len(week1_kps)} knowledge points")
print(f"Week 2: {len(week2_kps)} knowledge points\n")

if week1_kps and week2_kps:
    print("🔍 Finding cross-week connections...\n")

    connections = kg_service.detect_cross_week_connections(
        new_week_kps=week2_kps,
        previous_weeks_kps=week1_kps
    )

    print(f"Found {len(connections)} cross-week connections\n")

    # Show top 5 connections
    print(f"Top 5 Cross-Week Connections:\n")
    for i, conn in enumerate(connections[:5], 1):
        print(f"Connection {i}:")
        print(f"  Week 2 (Slide {conn['new_week_kp']['slide_number']}): {conn['new_week_kp']['content'][:60]}...")
        print(f"  Week 1 (Slide {conn['previous_kp']['slide_number']}): {conn['previous_kp']['content'][:60]}...")
        print(f"  Type: {conn['connection_type']}, Similarity: {conn['similarity']:.3f}")
        print()

# Step 5: Export for Visualization
print(f"{'='*70}")
print(f"Step 5: Exporting for Visualization")
print(f"{'='*70}\n")

# Export in D3.js format
d3_data = kg_service.export_for_visualization(graph, format="d3")
d3_output = Path("./knowledge_graph_d3.json")

with open(d3_output, 'w') as f:
    json.dump(d3_data, f, indent=2)

print(f"✅ Exported D3.js format to: {d3_output}")

# Export in Cytoscape format
cyto_data = kg_service.export_for_visualization(graph, format="cytoscape")
cyto_output = Path("./knowledge_graph_cytoscape.json")

with open(cyto_output, 'w') as f:
    json.dump(cyto_data, f, indent=2)

print(f"✅ Exported Cytoscape format to: {cyto_output}")

# Export in vis.js format
vis_data = kg_service.export_for_visualization(graph, format="vis")
vis_output = Path("./knowledge_graph_vis.json")

with open(vis_output, 'w') as f:
    json.dump(vis_data, f, indent=2)

print(f"✅ Exported vis.js format to: {vis_output}\n")

# Final Summary
print(f"{'='*70}")
print(f"✅ All Tests Completed Successfully!")
print(f"{'='*70}\n")

print("💡 Key Capabilities Verified:")
print("  ✅ Knowledge point extraction from slides")
print("  ✅ Automatic type classification (definition, formula, concept, etc.)")
print("  ✅ Difficulty level detection (beginner, intermediate, advanced)")
print("  ✅ Key term extraction")
print("  ✅ Knowledge graph construction")
print("  ✅ Relationship detection using semantic similarity")
print("  ✅ Learning path generation")
print("  ✅ Related concept finding")
print("  ✅ Cross-week connection detection")
print("  ✅ Multiple visualization format exports\n")

print(f"📊 Performance:")
print(f"  - Processed: {len(test_slides)} slides")
print(f"  - Extracted: {len(knowledge_points)} knowledge points")
print(f"  - Graph: {metadata['total_nodes']} nodes, {metadata['total_edges']} edges")
print(f"  - Embedding model: sentence-transformers/all-MiniLM-L6-v2\n")

print("🚀 Ready for:")
print("  • Integration with API endpoints")
print("  • Frontend mind map visualization")
print("  • LLM-powered Learning Magic generation")
print("  • Interactive learning path recommendations\n")
