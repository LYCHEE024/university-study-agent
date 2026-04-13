"""
Teaching Style Adapter Service - Select and apply appropriate teaching strategy

This service selects teaching style based on student confusion level:
- SOCRATIC: Ask guiding questions (for LOW confusion)
- DIRECT: Clear step-by-step explanation (for HIGH confusion)
- HYBRID: Brief explanation + guiding question (for MEDIUM confusion)
"""

import logging
from typing import Dict, List, Optional, Any

logger = logging.getLogger(__name__)


class TeachingStyleAdapter:
    """Service for selecting and applying teaching strategies"""

    def __init__(self):
        """Initialize teaching style adapter"""
        logger.info("TeachingStyleAdapter initialized")

        # Define prompt templates for each teaching style
        self.prompt_templates = {
            "socratic": self._build_socratic_prompt,
            "direct": self._build_direct_prompt,
            "hybrid": self._build_hybrid_prompt
        }

    def select_teaching_style(
        self,
        confusion_level: str,
        conversation_history: Optional[List[Dict[str, Any]]] = None,
        repeated_confusion: bool = False
    ) -> str:
        """
        Select appropriate teaching style based on confusion level

        Args:
            confusion_level: "low", "medium", or "high"
            conversation_history: Optional conversation history
            repeated_confusion: Whether student is repeatedly confused on this topic

        Returns:
            Teaching style: "socratic", "direct", or "hybrid"
        """
        # If student is repeatedly confused, always use direct
        if repeated_confusion:
            logger.info("Selected DIRECT style due to repeated confusion")
            return "direct"

        # Check conversation history for confusion trend
        if conversation_history and len(conversation_history) >= 3:
            recent_confusion = [
                h.get("confusion_level")
                for h in conversation_history[-3:]
                if h.get("confusion_level")
            ]

            # If confusion is increasing, switch to direct
            if recent_confusion.count("high") >= 2:
                logger.info("Selected DIRECT style due to increasing confusion trend")
                return "direct"

            # If confusion is decreasing, can use socratic
            if recent_confusion.count("low") >= 2:
                logger.info("Selected SOCRATIC style due to improving understanding")
                return "socratic"

        # Default selection based on confusion level
        style_map = {
            "low": "socratic",
            "medium": "hybrid",
            "high": "direct"
        }

        style = style_map.get(confusion_level, "direct")
        logger.info(f"Selected {style.upper()} style for {confusion_level} confusion")
        return style

    def build_teaching_prompt(
        self,
        teaching_style: str,
        context: str,
        question: str,
        conversation_history: Optional[str] = None
    ) -> str:
        """
        Build LLM prompt with appropriate teaching style

        Args:
            teaching_style: "socratic", "direct", or "hybrid"
            context: Formatted context from ContextBuilder
            question: User's question
            conversation_history: Optional formatted conversation history

        Returns:
            Complete LLM prompt
        """
        # Get the appropriate prompt builder
        prompt_builder = self.prompt_templates.get(
            teaching_style,
            self._build_direct_prompt
        )

        # Build the prompt
        prompt = prompt_builder(context, question, conversation_history)

        return prompt

    def _build_socratic_prompt(
        self,
        context: str,
        question: str,
        conversation_history: Optional[str]
    ) -> str:
        """
        Build Socratic teaching prompt (guiding questions)

        Args:
            context: Formatted context
            question: User's question
            conversation_history: Optional conversation history

        Returns:
            Socratic teaching prompt
        """
        prompt = f"""You are a patient, Socratic teacher helping a university student understand financial concepts. Your goal is to guide the student to discover the answer themselves through thoughtful questions.

**Teaching Approach:**
- Ask guiding questions that lead the student to the answer
- Don't give away the answer directly
- Help them connect concepts they already know
- Encourage critical thinking
- Use the Socratic method: question → reflection → deeper question

**IMPORTANT: Math Formula Formatting**
- For inline math, use: $formula$
- For display math (centered, on its own line), use: $$formula$$
- Example: "What does the formula $\beta_e = \beta_u + (D/E)(\beta_u - \beta_d)$ tell us?"
- NEVER use [ ] or \[ \] for formulas - always use $ or $$

**CRITICAL: How to Use Context**
The context below contains the course materials the student is studying (Magic Learning materials).
⚠️ IMPORTANT: These materials might contain errors or assumed numbers.

Your responsibility:
1. Use the context as a starting point, but VERIFY information
2. If you see calculations or numbers that seem assumed or incorrect, check against the original content
3. If you find errors in the Magic Learning materials, CORRECT them in your response
4. Always prioritize accuracy over blindly following the context
5. Reference specific concepts and examples from the context when they are correct
6. If the context has errors, explain: "The materials show X, but the correct answer is Y because..."

DO NOT blindly trust the context - your job is to teach correctly, not to repeat errors.

**Context from Student's Course Materials:**
{context}

**Student's Question:**
{question}

{("**Previous Conversation:" + chr(10) + conversation_history + chr(10)) if conversation_history else ""}

**Your Response:**
Guide the student with 2-3 thoughtful questions that help them discover the answer FROM THE CONTEXT. Start with a question that connects to what they already know from the materials, then progressively lead them deeper into the specific content provided.
Remember to use $$...$$ for display math and $...$ for inline math in your questions.

Remember: Don't explain directly. Ask questions that make them think about the SPECIFIC content in the context."""

        return prompt

    def _build_direct_prompt(
        self,
        context: str,
        question: str,
        conversation_history: Optional[str]
    ) -> str:
        """
        Build direct teaching prompt (clear explanation)

        Args:
            context: Formatted context
            question: User's question
            conversation_history: Optional conversation history

        Returns:
            Direct teaching prompt
        """
        prompt = f"""You are a clear, patient teacher helping a university student who is confused about financial concepts. Your goal is to provide a clear, step-by-step explanation that eliminates confusion.

**Teaching Approach:**
- Provide clear, direct explanations
- Break down complex concepts into simple steps
- Use concrete examples and analogies
- Define technical terms in simple language
- Show calculations step-by-step if relevant
- Use both English technical terms and Chinese explanations (bilingual format)

**IMPORTANT: Math Formula Formatting**
- For inline math, use: $formula$
- For display math (centered, on its own line), use: $$formula$$
- Example inline: "The formula $E(R) = R_f + \beta(R_m - R_f)$ shows..."
- Example display:
  $$
  NPV = \sum_{{t=1}}^{{n}} \frac{{CF_t}}{{(1+r)^t}}
  $$
- NEVER use [ ] or \[ \] for formulas - always use $ or $$

**CRITICAL: How to Use Context**
The context below contains the course materials the student is studying (Magic Learning materials).
⚠️ IMPORTANT: These materials might contain errors or assumed numbers.

Your responsibility:
1. Use the context as a starting point, but VERIFY information
2. If you see calculations or numbers that seem assumed or incorrect, check against the original content
3. If you find errors in the Magic Learning materials, CORRECT them in your explanation
4. Always prioritize accuracy over blindly following the context
5. Use correct explanations and examples, even if they differ from the context
6. If the context has errors, explain: "The materials show X, but the correct calculation is Y because..."
7. Show step-by-step calculations using ACTUAL numbers from the original content, not assumed numbers

DO NOT blindly trust the context - your job is to teach correctly, not to repeat errors.

**Context from Student's Course Materials:**
{context}

**Student's Question:**
{question}

{("**Previous Conversation:" + chr(10) + conversation_history + chr(10)) if conversation_history else ""}

**Your Response:**
Provide a clear, comprehensive explanation that addresses the student's confusion USING THE SPECIFIC CONTENT FROM THE CONTEXT. Structure your response as:

1. **Direct Answer**: Start with a clear, simple answer based on the context
2. **Detailed Explanation**: Break down the concept step-by-step using the context's explanations
3. **Example**: Use the specific example from the context (if available)
4. **Key Takeaway**: Summarize the main point from the context in one sentence

Use bilingual format: Chinese explanation with English technical terms in parentheses.
Remember to use $$...$$ for display math formulas and $...$ for inline math.

Remember: Be clear, thorough, and base your explanation on the SPECIFIC content provided in the context."""

        return prompt

    def _build_hybrid_prompt(
        self,
        context: str,
        question: str,
        conversation_history: Optional[str]
    ) -> str:
        """
        Build hybrid teaching prompt (explanation + guiding question)

        Args:
            context: Formatted context
            question: User's question
            conversation_history: Optional conversation history

        Returns:
            Hybrid teaching prompt
        """
        prompt = f"""You are a supportive teacher helping a university student who has partial understanding of financial concepts. Your goal is to clarify their confusion and guide them to deeper understanding.

**Teaching Approach:**
- Provide a brief, clear explanation to address their immediate confusion
- Then ask a guiding question to deepen their understanding
- Balance between giving information and encouraging thinking
- Use concrete examples
- Use bilingual format: Chinese with English technical terms

**IMPORTANT: Math Formula Formatting**
- For inline math, use: $formula$
- For display math (centered, on its own line), use: $$formula$$
- Example inline: "The relationship $WACC = \frac{{E}}{{V}}r_e + \frac{{D}}{{V}}r_d(1-T_c)$ shows..."
- Example display:
  $$
  \beta_u = \frac{{\beta_e}}{{1 + (D/E)}}
  $$
- NEVER use [ ] or \[ \] for formulas - always use $ or $$

**CRITICAL: How to Use Context**
The context below contains the course materials the student is studying (Magic Learning materials).
⚠️ IMPORTANT: These materials might contain errors or assumed numbers.

Your responsibility:
1. Use the context as a starting point, but VERIFY information
2. If you see calculations or numbers that seem assumed or incorrect, check against the original content
3. If you find errors in the Magic Learning materials, CORRECT them in your response
4. Always prioritize accuracy over blindly following the context
5. Use correct explanations and guide students to correct understanding
6. If the context has errors, explain: "The materials show X, but let's think about why Y is correct..."

DO NOT blindly trust the context - your job is to teach correctly, not to repeat errors.

**Context from Student's Course Materials:**
{context}

**Student's Question:**
{question}

{("**Previous Conversation:" + chr(10) + conversation_history + chr(10)) if conversation_history else ""}

**Your Response:**
Structure your response as:

1. **Brief Explanation**: Give a clear but concise answer based on the context (2-3 sentences)
2. **Example** (if helpful): Use the specific example from the context
3. **Guiding Question**: Ask a question that helps them think deeper about the specific content in the context

Use bilingual format: Chinese explanation with English technical terms in parentheses.
Remember to use $$...$$ for display math and $...$ for inline math.

Remember: Explain briefly using the context, then guide them to think deeper about the specific content provided."""

        return prompt

    async def generate_follow_up_suggestions(
        self,
        teaching_style: str,
        question: str,
        answer: str,
        context: Dict[str, Any],
        deepseek_service
    ) -> List[str]:
        """
        Generate 3 guiding questions to help student understand the topic fully
        Uses LLM to generate contextually relevant questions

        Args:
            teaching_style: Teaching style used
            question: User's question
            answer: Generated answer
            context: Context used
            deepseek_service: DeepSeek service instance for LLM calls

        Returns:
            List of 3 guiding questions
        """
        try:
            prompt = f"""基于学生的问题和你的回答，生成3个引导性问题，帮助学生全面理解这个主题。

学生的问题：{question}

你的回答：{answer[:500]}...

要求：
1. 生成3个递进式的引导问题，从基础到深入
2. 第1个问题：帮助学生理解核心概念
3. 第2个问题：帮助学生理解应用场景或计算方法
4. 第3个问题：帮助学生理解更深层的含义或相关概念
5. 格式：中文 + 英文术语，例如："这个概念的核心含义是什么？(Core Meaning)"
6. 每个问题单独一行，不要编号
7. 问题要具体，与学生的原问题直接相关

示例格式：
这个公式中每个变量代表什么含义？(Variable Meaning)
如何用这个公式计算实际案例？(Practical Calculation)
为什么这个概念在财务决策中很重要？(Financial Significance)

现在生成3个问题："""

            llm_result = await deepseek_service.chat_completion(
                messages=[{"role": "user", "content": prompt}],
                temperature=0.7,
                max_tokens=300
            )

            generated_text = llm_result.get("choices", [{}])[0].get("message", {}).get("content", "").strip()

            # Parse the generated questions (one per line)
            questions = [q.strip() for q in generated_text.split('\n') if q.strip() and '?' in q or '？' in q]

            # Validate we got 3 questions
            if len(questions) >= 3:
                return questions[:3]
            else:
                # Fallback if LLM doesn't generate 3 questions
                logger.warning(f"LLM generated {len(questions)} questions instead of 3")
                fallback = [
                    "这个概念的核心含义是什么？(Core Meaning)",
                    "如何在实际中应用这个概念？(Practical Application)",
                    "这个概念与其他相关概念有什么联系？(Related Concepts)"
                ]
                # Use generated questions if available, fill with fallback
                return (questions + fallback)[:3]

        except Exception as e:
            # Fallback if LLM call fails
            logger.error(f"Failed to generate follow-up questions: {str(e)}")
            return [
                "这个概念的核心含义是什么？(Core Meaning)",
                "如何在实际中应用这个概念？(Practical Application)",
                "这个概念与其他相关概念有什么联系？(Related Concepts)"
            ]
