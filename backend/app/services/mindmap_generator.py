"""
Mind Map Generator Service
Generates knowledge graph visualization from knowledge points
"""
import json
import logging
from typing import List, Dict, Any

from app.services.deepseek_service import DeepSeekService

logger = logging.getLogger(__name__)


class MindMapGenerator:
    """Generate mind map (knowledge graph) showing concept relationships"""

    def __init__(self, deepseek_service: DeepSeekService):
        self.deepseek = deepseek_service

    async def generate_mindmap(
        self,
        knowledge_points: List[Dict[str, Any]],
        subject: str
    ) -> Dict[str, Any]:
        """
        Generate mind map showing relationships between concepts

        Args:
            knowledge_points: List of knowledge points
            subject: Subject name

        Returns:
            Dict with nodes and edges for knowledge graph
        """
        logger.info(f"Generating mind map for {subject}")

        # Extract main concepts (definitions, theorems, formulas)
        concepts = [
            kp['content']
            for kp in knowledge_points
            if kp['type'] in ['definition', 'theorem', 'formula']
        ][:15]  # Limit to 15 concepts for clarity

        logger.info(f"Analyzing {len(concepts)} concepts for relationships")

        prompt = f"""You are analyzing knowledge relationships for {subject}.

Extract the key concepts and their relationships from this content:

{json.dumps(concepts, indent=2, ensure_ascii=False)}

Generate a knowledge graph in JSON format with:

1. **nodes**: List of concept nodes
   - id: Short identifier (lowercase_with_underscores)
   - label: Display name
   - type: "concept", "property", "example", or "process"

2. **edges**: List of relationships between nodes
   - from: Source node id
   - to: Target node id
   - label: Relationship type ("has", "requires", "leads_to", "is_type_of", "used_in", etc.)

Example format:
{{
  "nodes": [
    {{"id": "bond", "label": "Bond", "type": "concept"}},
    {{"id": "coupon_rate", "label": "Coupon Rate", "type": "property"}},
    {{"id": "par_value", "label": "Par Value", "type": "property"}}
  ],
  "edges": [
    {{"from": "bond", "to": "coupon_rate", "label": "has"}},
    {{"from": "bond", "to": "par_value", "label": "has"}}
  ]
}}

Create a clear, hierarchical knowledge graph showing:
- Main concepts at the center
- Properties and components connected to concepts
- Processes and relationships showing how concepts interact

Return ONLY valid JSON without any markdown formatting or code blocks.
"""

        response = await self.deepseek.generate_text_async(
            prompt=prompt,
            system_message="You are extracting knowledge graph relationships. Return only valid JSON.",
            max_tokens=2000,
            temperature=0.3  # Lower temperature for structured output
        )

        # Clean response (remove markdown code blocks if present)
        cleaned_response = response.strip()
        if cleaned_response.startswith('```'):
            # Remove code fence
            lines = cleaned_response.split('\n')
            cleaned_response = '\n'.join(lines[1:-1] if lines[-1].strip() == '```' else lines[1:])

        # Remove any remaining markdown
        cleaned_response = cleaned_response.replace('```json', '').replace('```', '').strip()

        try:
            mindmap_data = json.loads(cleaned_response)

            # Validate structure
            if 'nodes' not in mindmap_data or 'edges' not in mindmap_data:
                raise ValueError("Missing nodes or edges in response")

            logger.info(f"Generated mind map with {len(mindmap_data['nodes'])} nodes and {len(mindmap_data['edges'])} edges")

            return mindmap_data

        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse mind map JSON: {e}")
            logger.error(f"Response was: {cleaned_response[:500]}")

            # Return a simple fallback structure
            return {
                "nodes": [
                    {"id": "main_topic", "label": subject, "type": "concept"}
                ],
                "edges": [],
                "error": "Failed to generate detailed mind map"
            }
