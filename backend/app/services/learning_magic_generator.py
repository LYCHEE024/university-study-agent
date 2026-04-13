"""
Learning Magic Generator Service
Generates 5-phase scaffolded learning materials using pedagogical prompts
"""
import asyncio
import json
import logging
from typing import List, Dict, Any, Optional
from datetime import datetime

from app.services.deepseek_service import DeepSeekService
from app.services.rag_service import RAGService

logger = logging.getLogger(__name__)


class LearningMagicGenerator:
    """Generate 5-phase Learning Magic documents using Scaffolded Exploration method"""

    def __init__(
        self,
        deepseek_service: DeepSeekService,
        rag_service: Optional[RAGService] = None
    ):
        self.deepseek = deepseek_service
        self.rag = rag_service

    async def generate_complete_document(
        self,
        knowledge_points: List[Dict[str, Any]],
        subject: str,
        week_number: int,
        student_level: str = "intermediate",
        language: str = "en"
    ) -> Dict[str, Any]:
        """
        Generate complete Learning Magic document with all 5 phases in parallel

        Args:
            knowledge_points: List of knowledge points from knowledge_extractor
            subject: Subject name (e.g., "Bonds")
            week_number: Week number in course
            student_level: beginner, intermediate, or advanced
            language: en or bilingual

        Returns:
            Complete document with all 5 phases
        """
        logger.info(f"Generating Learning Magic for {subject}, Week {week_number}")
        logger.info(f"Total knowledge points: {len(knowledge_points)}")

        # Separate questions from concepts
        questions_from_ppt = [kp for kp in knowledge_points if kp['is_question']]
        concepts = [kp for kp in knowledge_points if not kp['is_question']]

        logger.info(f"Questions from PPT: {len(questions_from_ppt)}")
        logger.info(f"Concepts: {len(concepts)}")

        # Generate all 5 phases in parallel
        start_time = datetime.now()

        phases_results = await asyncio.gather(
            self.generate_phase1(concepts, subject, week_number, student_level, language),
            self.generate_phase2(concepts, subject, week_number, student_level, language),
            self.generate_phase3(concepts, subject, week_number, student_level, language),
            self.generate_phase4(concepts, questions_from_ppt, subject, week_number, student_level, language),
            self.generate_phase5(concepts, subject, week_number, student_level, language),
            return_exceptions=True
        )

        end_time = datetime.now()
        generation_time = (end_time - start_time).total_seconds()

        # Check for errors
        for i, result in enumerate(phases_results):
            if isinstance(result, Exception):
                logger.error(f"Phase {i+1} failed: {str(result)}")
                raise result

        # Build final document
        difficulty_dist = self._get_difficulty_distribution(knowledge_points)

        document = {
            "subject": subject,
            "week_number": week_number,
            "student_level": student_level,
            "language": language,
            "generated_at": datetime.now().isoformat(),
            "generation_time": generation_time,
            "phases": {
                "phase1_foundation_curiosity": phases_results[0],
                "phase2_conceptual_scaffolding": phases_results[1],
                "phase3_methodology": phases_results[2],
                "phase4_guided_practice": phases_results[3],
                "phase5_metacognition": phases_results[4]
            },
            "metadata": {
                "total_knowledge_points": len(knowledge_points),
                "total_concepts": len(concepts),
                "total_questions_from_ppt": len(questions_from_ppt),
                "difficulty_distribution": difficulty_dist
            }
        }

        logger.info(f"Learning Magic generation complete in {generation_time:.1f}s")

        return document

    async def generate_phase1(
        self,
        knowledge_points: List[Dict[str, Any]],
        subject: str,
        week_number: int,
        student_level: str,
        language: str
    ) -> Dict[str, Any]:
        """Phase 1: Foundation & Curiosity (The 'Why')"""

        logger.info("Generating Phase 1: Foundation & Curiosity")

        # Get core concepts for preview
        core_concepts = [kp['content'] for kp in knowledge_points[:5] if kp['type'] == 'definition']

        prompt = f"""You are a university professor teaching {subject} (Week {week_number}) to {student_level} students.

**Phase 1: Foundation & Curiosity - Connect to Real-World Relevance**

Your goal: Get students excited about THIS WEEK'S topic by showing WHY it matters.

Core concepts to preview:
{json.dumps(core_concepts, indent=2, ensure_ascii=False)}

Generate Phase 1 with these sections:

## 1. The Big Picture
- What is the CENTRAL QUESTION this week tries to answer?
- Brief history: How did this concept develop?
- Mental map: Where does this fit in the overall course?

## 2. Review Questions (3 questions)
Link to previous weeks' concepts. Use this format:
1. From [previous topic], what is [relevant concept]?
2. Considering [prior knowledge], how does [concept] relate to [new topic]?
3. Based on [foundation], why might [scenario] happen?

## 3. Why This Matters
- Real-world application with compelling example
- Career relevance (what professionals use this for)
- Daily life impact
- What students will be able to DO after mastering this

## 4. Key Concepts Preview
List 3-5 core concepts students will master this week. Make them sound interesting!

{"BILINGUAL NOTE: Add Chinese translations for key terms in parentheses. Example: 'bond (债券)'" if language == "bilingual" else ""}

Language: {"English with Chinese translations" if language == "bilingual" else "English"}
Tone: Engaging, teacher-like, conversational but rigorous.
Length: 600-800 words
"""

        response = await self.deepseek.generate_text_async(
            prompt=prompt,
            system_message="You are a pedagogical expert using the Scaffolded Exploration method. Your goal is to activate curiosity and show real-world relevance.",
            max_tokens=2000,
            temperature=0.7
        )

        return {
            "title": "Foundation & Curiosity",
            "description": "Connect to real-world relevance and activate prior knowledge",
            "content": response
        }

    async def generate_phase2(
        self,
        knowledge_points: List[Dict[str, Any]],
        subject: str,
        week_number: int,
        student_level: str,
        language: str
    ) -> Dict[str, Any]:
        """Phase 2: Conceptual Scaffolding (The 'What')"""

        logger.info("Generating Phase 2: Conceptual Scaffolding")

        # Select 3-5 most important concepts
        core_concepts = self._select_core_concepts(knowledge_points, max_concepts=5)

        prompt = f"""You are a university professor teaching {subject} (Week {week_number}).

**Phase 2: Conceptual Scaffolding - Build First Principles**

Teach these {len(core_concepts)} fundamental concepts as building blocks.

Concepts to teach:
{json.dumps(core_concepts, indent=2, ensure_ascii=False)}

For EACH concept, provide:

## Concept [N]: [Concept Name]

### Clear Definition
One-sentence technical definition.

### Intuitive Explanation
Analogy or metaphor that makes it memorable.
Example: "Think of a bond as an IOU with a schedule..."

### Real-World Example
Specific, relatable scenario that students can visualize.
Example: "Your city issues municipal bonds to build a library..."

### Key Formula/Relationship
Mathematical expression or logical relationship (if applicable).

### Visual Diagram (ASCII)
Simple ASCII diagram showing relationships or structure.

---

After all concepts, provide:

## Glossary
Key terms and their definitions.

## Concept Map
Show how these {len(core_concepts)} concepts connect to each other.

{"BILINGUAL NOTE: For each key term, add Chinese translation in parentheses" if language == "bilingual" else ""}

Language: {"English with Chinese translations for technical terms" if language == "bilingual" else "English"}
Tone: Clear, patient, like explaining to a friend. Use analogies liberally.
Length: 1000-1500 words
"""

        response = await self.deepseek.generate_text_async(
            prompt=prompt,
            system_message="You are teaching first principles. Use analogies, metaphors, and visual aids to make abstract concepts concrete.",
            max_tokens=4000,
            temperature=0.7
        )

        return {
            "title": "Conceptual Scaffolding",
            "description": "Build fundamental concepts using analogies and first principles",
            "content": response,
            "concepts_count": len(core_concepts)
        }

    async def generate_phase3(
        self,
        knowledge_points: List[Dict[str, Any]],
        subject: str,
        week_number: int,
        student_level: str,
        language: str
    ) -> Dict[str, Any]:
        """Phase 3: Methodology (The 'How')"""

        logger.info("Generating Phase 3: Methodology")

        # Find examples and worked problems
        examples = [kp for kp in knowledge_points if kp['type'] == 'example'][:3]

        prompt = f"""You are a university professor teaching {subject} (Week {week_number}).

**Phase 3: Methodology - Demonstrate Expert Thinking**

Show students HOW experts think through problems using the "THINK-ALOUD" method.

Examples to demonstrate:
{json.dumps(examples, indent=2, ensure_ascii=False) if examples else "No specific examples found - create 2-3 representative examples"}

For each example, use this structure:

## Example [N]: [Problem Name]

### The Problem
State the problem clearly.

### Expert's Thought Process (Think-Aloud)
Narrate your thinking step-by-step:
- "When I see this problem, I first ask myself..."
- "The key insight is recognizing that..."
- "A common trap would be to... but instead I..."
- "This reminds me of [pattern]..."

### Step-by-Step Solution
1. [What to do and WHY you're doing it]
2. [Calculation + reasoning behind the approach]
3. [Next step with justification]
...

### Verification
"How do I know this is right? Let me check..."
[Verification method]

### Pattern Recognition
"This is an example of [general pattern]. Similar problems include..."

---

## Resources for Further Learning
Curate 2-3 foundational resources:
- Textbook sections
- Video explanations
- Practice problem banks

Language: {"English with Chinese" if language == "bilingual" else "English"}
Tone: "Let me show you how I think about this..." - metacognitive and transparent
Length: 900-1200 words
"""

        response = await self.deepseek.generate_text_async(
            prompt=prompt,
            system_message="You are demonstrating expert metacognition. Think aloud to show your problem-solving process transparently.",
            max_tokens=3000,
            temperature=0.7
        )

        return {
            "title": "Methodology",
            "description": "Demonstrate expert thinking patterns using think-aloud method",
            "content": response
        }

    async def generate_phase4(
        self,
        knowledge_points: List[Dict[str, Any]],
        questions_from_ppt: List[Dict[str, Any]],
        subject: str,
        week_number: int,
        student_level: str,
        language: str
    ) -> Dict[str, Any]:
        """Phase 4: Guided Practice (The 'Do')"""

        logger.info("Generating Phase 4: Guided Practice")
        logger.info(f"PPT questions: {len(questions_from_ppt)}")

        # Select up to 3 questions from PPT
        ppt_q = questions_from_ppt[:3] if questions_from_ppt else []

        # Get concepts for analogy questions
        concepts = [kp for kp in knowledge_points if kp['type'] in ['definition', 'theorem']][:3]

        prompt = f"""You are a university professor teaching {subject} (Week {week_number}).

**Phase 4: Guided Practice - "I Do, We Do, You Do" Model**

PART A: Questions from Course Material
{json.dumps(ppt_q, indent=2, ensure_ascii=False) if ppt_q else "No questions found in PPT - create 2 practice problems"}

For each question, provide:

## Question [N] {"(from PPT)" if ppt_q else "(Practice Problem)"}
[Question text]

**I DO (Teacher demonstrates):**
"Let me solve this first to show you the approach..."
[Complete solution with reasoning at each step]

**WE DO (Guided practice):**
"Now let's try a variation together. I'll guide you through it..."
[Similar problem with scaffolding hints]
"If you get stuck, ask yourself: [guiding question]"

**YOU DO (Independent):**
"Your turn - try this one independently:"
[Slightly harder variation]
[Provide answer key at the end]

---

PART B: Analogy Questions (Simple → Hard Progression)

Generate 2-3 analogy questions that test understanding through analogies.

## Analogy Question 1 (Simple)
"If [concept A] is like [familiar thing], then what would [concept B] be in that analogy?"
Example: "If a bond is like an IOU, what would the coupon rate be?"
[Answer with explanation]

## Analogy Question 2 (Medium)
[More complex analogy requiring synthesis of multiple concepts]
[Answer with explanation]

## Analogy Question 3 (Hard - Optional)
[Analogy requiring transfer to completely new domain]
[Answer with explanation]

Language: {"English with Chinese" if language == "bilingual" else "English"}
Tone: Scaffolded from dependent (I Do) to independent (You Do)
Length: 1000-1500 words
"""

        response = await self.deepseek.generate_text_async(
            prompt=prompt,
            system_message="You are scaffolding practice from full support to independence. Use the gradual release model: I Do, We Do, You Do.",
            max_tokens=4000,
            temperature=0.7
        )

        return {
            "title": "Guided Practice",
            "description": "Practice with scaffolding (I Do, We Do, You Do) and analogy questions",
            "content": response,
            "ppt_questions_count": len(ppt_q)
        }

    async def generate_phase5(
        self,
        knowledge_points: List[Dict[str, Any]],
        subject: str,
        week_number: int,
        student_level: str,
        language: str
    ) -> Dict[str, Any]:
        """Phase 5: Metacognition (The 'Reflect')"""

        logger.info("Generating Phase 5: Metacognition")

        prompt = f"""You are a university professor teaching {subject} (Week {week_number}).

**Phase 5: Metacognition - Reflect and Connect**

Help students consolidate learning through metacognitive reflection.

## 1. Summary
Concise recap of this week's key insights (2-3 paragraphs).
Focus on the big ideas, not just facts.

## 2. Reflection Questions

### Self-Assessment
1. **What is the muddiest point?**
   "What concept or idea from this week still feels unclear or confusing to you?"

2. **What was most exciting?**
   "What idea, connection, or 'aha moment' excited you most this week? Why?"

3. **How does this connect to previous weeks?**
   "What concepts from Weeks 1-{week_number-1 if week_number > 1 else 1} did you use or build upon this week?"

4. **Synthesis Question**
   "In your own words, explain [core concept] to someone who has never studied {subject}."

## 3. Connections

### To Previous Content (Weeks 1-{week_number-1 if week_number > 1 else 1})
How does this week build on prior learning? Name specific concepts.

### To Future Topics
Where will these concepts appear later in the course?
What will you be able to do once you master what's coming next?

### To Real World
Where will you encounter these ideas in:
- Professional career contexts
- Daily life decisions
- Current events and news

## 4. Study Tips (3 actionable strategies)

Provide 3 different types of strategies:

1. **Visual/Spatial Strategy**
   Example: "Draw a timeline before calculating..."

2. **Verbal/Teaching Strategy**
   Example: "Explain the concept to a friend as if telling a story..."

3. **Active Practice Strategy**
   Example: "Re-calculate examples with different variables..."

Language: {"English with Chinese" if language == "bilingual" else "English"}
Tone: Reflective, metacognitive, empowering. Help students become aware of their own thinking.
Length: 800-1000 words
"""

        response = await self.deepseek.generate_text_async(
            prompt=prompt,
            system_message="You are facilitating deep reflection and metacognition. Help students think about their thinking and connect knowledge across time.",
            max_tokens=2500,
            temperature=0.7
        )

        return {
            "title": "Reflection & Connection",
            "description": "Consolidate learning through metacognitive reflection",
            "content": response
        }

    def _select_core_concepts(
        self,
        knowledge_points: List[Dict[str, Any]],
        max_concepts: int = 5
    ) -> List[Dict[str, Any]]:
        """Select most important concepts for Phase 2"""

        # Prioritize definitions and theorems
        definitions = [kp for kp in knowledge_points if kp['type'] == 'definition']
        theorems = [kp for kp in knowledge_points if kp['type'] == 'theorem']

        # Combine and take first N
        core = definitions + theorems
        return core[:max_concepts]

    def _get_difficulty_distribution(
        self,
        knowledge_points: List[Dict[str, Any]]
    ) -> Dict[str, int]:
        """Get distribution of difficulty levels"""

        dist = {
            "beginner": 0,
            "intermediate": 0,
            "advanced": 0
        }

        for kp in knowledge_points:
            difficulty = kp.get('difficulty', 'intermediate')
            dist[difficulty] = dist.get(difficulty, 0) + 1

        return dist
