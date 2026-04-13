"""
Subject-Agnostic Configuration System

Provides flexible configuration for different academic subjects:
- Finance, Physics, Chemistry, Biology, Mathematics, and more
- Auto-detection based on document content analysis
- Per-subject configurations for case study detection, number indicators, analogies, etc.

This eliminates hardcoded finance assumptions and enables universal subject support.
"""

from enum import Enum
from dataclasses import dataclass
from typing import List, Dict, Optional
import re
import logging

logger = logging.getLogger(__name__)


class SubjectType(Enum):
    """Supported academic subjects"""
    FINANCE = "finance"
    PHYSICS = "physics"
    CHEMISTRY = "chemistry"
    BIOLOGY = "biology"
    MATHEMATICS = "mathematics"
    ECONOMICS = "economics"
    COMPUTER_SCIENCE = "computer_science"
    GENERIC = "generic"  # Fallback for unknown subjects


@dataclass
class SubjectConfig:
    """
    Configuration for a specific academic subject

    Attributes:
        subject_type: The subject type enum
        case_study_keywords: Keywords that indicate multi-page case studies
        number_indicators: Symbols/units that indicate significant numbers
        significant_number_threshold: Minimum value to consider a number significant
        entity_keywords: Keywords for detecting entities in semantic analysis
        analogy_examples: Subject-appropriate analogy templates
        terminology_patterns: Regex patterns for subject-specific terminology
        forbidden_phrases: Phrases that should never appear in generated content
    """
    subject_type: SubjectType
    case_study_keywords: List[str]
    number_indicators: List[str]
    significant_number_threshold: float
    entity_keywords: List[str]
    analogy_examples: List[str]
    terminology_patterns: List[str]
    forbidden_phrases: List[str]


# ============================================================================
# FINANCE CONFIGURATION
# ============================================================================

FINANCE_CONFIG = SubjectConfig(
    subject_type=SubjectType.FINANCE,

    case_study_keywords=[
        'Corporation', 'Company', 'Inc', 'Ltd', 'LLC',
        'Project', 'Investment', 'Acquisition', 'Merger',
        'Case Study', 'Example', 'Scenario', 'Analysis',
        'Valuation', 'Portfolio', 'Asset', 'Security'
    ],

    number_indicators=[
        '$', '€', '£', '¥', 'USD', 'EUR', 'GBP', 'CNY',
        '%', 'percent', 'basis points', 'bps',
        'million', 'billion', 'trillion', 'M', 'B', 'T'
    ],

    significant_number_threshold=1000.0,

    entity_keywords=[
        'Corporation', 'Company', 'Firm', 'Enterprise', 'Business',
        'Bank', 'Fund', 'Portfolio', 'Investment', 'Asset',
        'Stock', 'Bond', 'Security', 'Derivative', 'Option'
    ],

    analogy_examples=[
        "投资组合期望回报 → 就像你的收入来源：工资占70%月入$5000，副业占30%月入$3000，总期望收入 = 0.7×$5000 + 0.3×$3000 = $4400。投资组合也是这样：每个资产按其占比贡献回报。",
        "折现率 → 像银行利率，钱放在银行会增值，所以未来的钱要折算成现在的价值",
        "现金流 → 像你的工资收入和日常开支，企业也有现金流入和流出",
        "净现值 (NPV) → 就像你买房子 - 你付出$100万，但未来能卖$120万，净赚$20万就是净现值",
        "投资回报率 → 像你买股票赚的钱除以你投入的本金"
    ],

    terminology_patterns=[
        r'\b(NPV|IRR|WACC|CAPM|APT|DCF|FCF|EBITDA|ROE|ROA)\b',
        r'\b(asset|liability|equity|revenue|expense|profit|loss)\b',
        r'\b(stock|bond|option|derivative|portfolio|diversification)\b',
        r'\b(discount rate|cash flow|present value|future value)\b',
        r'\b(valuation|merger|acquisition|leverage|capital structure)\b'
    ],

    forbidden_phrases=[
        '我是Hardy Hulley', '我是教授', '欢迎来到我的课堂',
        'I am Hardy Hulley', 'I am the professor', 'Welcome to my class'
    ]
)


# ============================================================================
# PHYSICS CONFIGURATION
# ============================================================================

PHYSICS_CONFIG = SubjectConfig(
    subject_type=SubjectType.PHYSICS,

    case_study_keywords=[
        'Experiment', 'Observation', 'Measurement', 'Test',
        'System', 'Particle', 'Object', 'Body',
        'Case Study', 'Example', 'Scenario', 'Problem',
        'Motion', 'Force', 'Energy', 'Wave'
    ],

    number_indicators=[
        'm', 'kg', 's', 'N', 'J', 'W', 'Pa', 'Hz',
        'm/s', 'm/s²', 'kg·m/s', 'N·m',
        'meter', 'kilogram', 'second', 'newton', 'joule',
        '×10^', 'e+', 'e-'  # Scientific notation
    ],

    significant_number_threshold=1.0,  # Much lower than finance

    entity_keywords=[
        'Particle', 'Object', 'Body', 'System', 'Field',
        'Wave', 'Photon', 'Electron', 'Atom', 'Molecule',
        'Force', 'Energy', 'Momentum', 'Velocity', 'Acceleration'
    ],

    analogy_examples=[
        "力 (Force) → 就像你推箱子，推得越用力，箱子加速越快",
        "动能 (Kinetic Energy) → 像汽车行驶的能量，速度越快，动能越大",
        "势能 (Potential Energy) → 像把球举高，位置越高，势能越大",
        "牛顿第二定律 F=ma → 力就像推力，质量像物体的惯性，加速度是运动变化的快慢",
        "波的干涉 → 像两个水波相遇，波峰遇波峰会加强，波峰遇波谷会减弱"
    ],

    terminology_patterns=[
        r'\b(F\s*=\s*ma|E\s*=\s*mc²|v\s*=\s*u\s*\+\s*at)\b',
        r'\b(force|energy|momentum|velocity|acceleration|mass)\b',
        r'\b(newton|joule|watt|pascal|hertz)\b',
        r'\b(kinetic|potential|thermal|mechanical|electrical)\b',
        r'\b(wave|particle|photon|electron|atom|molecule)\b'
    ],

    forbidden_phrases=[
        '我是教授', '欢迎来到我的课堂',
        'I am the professor', 'Welcome to my class'
    ]
)


# ============================================================================
# CHEMISTRY CONFIGURATION
# ============================================================================

CHEMISTRY_CONFIG = SubjectConfig(
    subject_type=SubjectType.CHEMISTRY,

    case_study_keywords=[
        'Reaction', 'Experiment', 'Synthesis', 'Analysis',
        'Compound', 'Molecule', 'Element', 'Substance',
        'Case Study', 'Example', 'Scenario', 'Problem',
        'Solution', 'Mixture', 'Product', 'Reactant'
    ],

    number_indicators=[
        'mol', 'g', 'L', 'M', 'mL', 'mg', 'mmol',
        'mol/L', 'g/mol', 'g/L', 'M',
        'pH', 'pKa', 'Kₐ', 'Kᵦ',
        '°C', 'K', 'atm', 'Pa', 'kPa'
    ],

    significant_number_threshold=1.0,

    entity_keywords=[
        'Molecule', 'Compound', 'Element', 'Atom', 'Ion',
        'Acid', 'Base', 'Salt', 'Catalyst', 'Enzyme',
        'Reactant', 'Product', 'Solution', 'Mixture', 'Solvent'
    ],

    analogy_examples=[
        "化学反应 (Chemical Reaction) → 就像做菜，原料（反应物）经过烹饪（反应）变成菜肴（产物）",
        "催化剂 (Catalyst) → 像媒人，帮助反应发生但自己不参与反应",
        "酸碱中和 (Acid-Base Neutralization) → 像正负电荷相遇，酸的H⁺和碱的OH⁻结合成水",
        "摩尔 (Mole) → 像一打鸡蛋是12个，一摩尔分子是6.02×10²³个",
        "化学平衡 (Chemical Equilibrium) → 像天平两边达到平衡，正反应和逆反应速率相等"
    ],

    terminology_patterns=[
        r'\b(H₂O|CO₂|NaCl|HCl|NaOH|H₂SO₄|CH₄)\b',
        r'\b(acid|base|salt|catalyst|enzyme|buffer)\b',
        r'\b(reaction|synthesis|decomposition|oxidation|reduction)\b',
        r'\b(mol|molar|molarity|concentration|pH|pKa)\b',
        r'\b(element|compound|molecule|atom|ion|electron)\b'
    ],

    forbidden_phrases=[
        '我是教授', '欢迎来到我的课堂',
        'I am the professor', 'Welcome to my class'
    ]
)


# ============================================================================
# BIOLOGY CONFIGURATION
# ============================================================================

BIOLOGY_CONFIG = SubjectConfig(
    subject_type=SubjectType.BIOLOGY,

    case_study_keywords=[
        'Organism', 'Species', 'Population', 'Ecosystem',
        'Experiment', 'Study', 'Observation', 'Research',
        'Case Study', 'Example', 'Scenario', 'Analysis',
        'Cell', 'Tissue', 'Organ', 'System'
    ],

    number_indicators=[
        'bp', 'kb', 'Mb', 'Gb',  # Base pairs
        'Da', 'kDa',  # Daltons
        'μm', 'nm', 'mm', 'cm',
        'mL', 'μL', 'mg', 'μg',
        '%', 'percent', 'ratio'
    ],

    significant_number_threshold=1.0,

    entity_keywords=[
        'Cell', 'Organism', 'Species', 'Population', 'Ecosystem',
        'DNA', 'RNA', 'Protein', 'Enzyme', 'Gene',
        'Tissue', 'Organ', 'System', 'Bacteria', 'Virus'
    ],

    analogy_examples=[
        "细胞 (Cell) → 就像一个工厂，有不同的车间（细胞器）负责不同的工作",
        "DNA → 像一本说明书，记录了制造蛋白质的所有指令",
        "酶 (Enzyme) → 像专业工具，每种酶只能催化特定的生化反应",
        "生态系统 (Ecosystem) → 像一个社区，不同生物相互依存、相互影响",
        "进化 (Evolution) → 像物种的优化过程，适应环境的个体更容易生存和繁殖"
    ],

    terminology_patterns=[
        r'\b(DNA|RNA|ATP|ADP|NADH|FADH₂)\b',
        r'\b(cell|tissue|organ|organism|species|population)\b',
        r'\b(gene|protein|enzyme|chromosome|mutation)\b',
        r'\b(photosynthesis|respiration|metabolism|mitosis|meiosis)\b',
        r'\b(evolution|natural selection|adaptation|biodiversity)\b'
    ],

    forbidden_phrases=[
        '我是教授', '欢迎来到我的课堂',
        'I am the professor', 'Welcome to my class'
    ]
)


# ============================================================================
# MATHEMATICS CONFIGURATION
# ============================================================================

MATHEMATICS_CONFIG = SubjectConfig(
    subject_type=SubjectType.MATHEMATICS,

    case_study_keywords=[
        'Theorem', 'Proof', 'Lemma', 'Corollary',
        'Problem', 'Example', 'Exercise', 'Application',
        'Case Study', 'Scenario', 'Analysis',
        'Function', 'Equation', 'Inequality', 'System'
    ],

    number_indicators=[
        '=', '≠', '<', '>', '≤', '≥', '≈',
        '∞', 'π', 'e', '√', '∑', '∫', '∂',
        'x', 'y', 'z', 'n', 'i', 'j', 'k'
    ],

    significant_number_threshold=1.0,

    entity_keywords=[
        'Function', 'Equation', 'Theorem', 'Proof', 'Lemma',
        'Set', 'Group', 'Ring', 'Field', 'Space',
        'Matrix', 'Vector', 'Scalar', 'Tensor', 'Operator'
    ],

    analogy_examples=[
        "函数 (Function) → 就像一台机器，输入x，输出f(x)，每个输入对应唯一输出",
        "导数 (Derivative) → 像瞬时速度，描述函数在某一点的变化率",
        "积分 (Integral) → 像累积过程，把无数个小块加起来得到总量",
        "向量 (Vector) → 像箭头，有大小（长度）和方向",
        "矩阵 (Matrix) → 像数据表格，可以表示线性变换或方程组"
    ],

    terminology_patterns=[
        r'\b(theorem|proof|lemma|corollary|axiom|proposition)\b',
        r'\b(function|equation|inequality|derivative|integral)\b',
        r'\b(matrix|vector|scalar|determinant|eigenvalue)\b',
        r'\b(set|group|ring|field|space|topology)\b',
        r'\b(limit|continuity|convergence|divergence)\b'
    ],

    forbidden_phrases=[
        '我是教授', '欢迎来到我的课堂',
        'I am the professor', 'Welcome to my class'
    ]
)


# ============================================================================
# GENERIC CONFIGURATION (Fallback for unknown subjects)
# ============================================================================

GENERIC_CONFIG = SubjectConfig(
    subject_type=SubjectType.GENERIC,

    case_study_keywords=[
        # Universal markers that work for any subject
        'case study', 'case:', 'example:', 'problem:', 'solution:',
        'illustration:', 'worked example', 'practice problem',
        'experiment', 'study', 'analysis', 'research',
        'part 1', 'part 2', 'continued', 'step 1', 'step 2'
    ],

    number_indicators=[
        # Universal number indicators
        '=', '%', '+', '-', '×', '÷',
        '$', '€', '£', '¥',  # Currency
        'm', 'kg', 's', 'L', 'mol',  # Units
        'percent', 'ratio', 'rate'
    ],

    significant_number_threshold=10.0,  # Lower threshold for generic subjects

    entity_keywords=[
        # Generic entity keywords
        'System', 'Process', 'Method', 'Model', 'Theory',
        'Concept', 'Principle', 'Framework', 'Structure',
        'Organization', 'Institution', 'Entity', 'Object'
    ],

    analogy_examples=[
        # Generic analogies that work for most subjects
        "概念 (Concept) → 就像一个工具，帮助我们理解和解决问题",
        "系统 (System) → 像一个机器，不同部分协同工作达到目标",
        "过程 (Process) → 像一系列步骤，按顺序执行完成任务",
        "关系 (Relationship) → 像事物之间的连接，相互影响和作用"
    ],

    terminology_patterns=[
        # Generic patterns that appear in academic texts
        r'\b(theory|concept|principle|method|approach|framework)\b',
        r'\b(analysis|synthesis|evaluation|application)\b',
        r'\b(system|process|structure|function|relationship)\b',
        r'\b(example|illustration|demonstration|case)\b'
    ],

    forbidden_phrases=[
        '我是教授', '欢迎来到我的课堂',
        'I am the professor', 'Welcome to my class'
    ]
)


# ============================================================================
# SUBJECT CONFIGURATION REGISTRY
# ============================================================================

SUBJECT_CONFIGS: Dict[SubjectType, SubjectConfig] = {
    SubjectType.FINANCE: FINANCE_CONFIG,
    SubjectType.PHYSICS: PHYSICS_CONFIG,
    SubjectType.CHEMISTRY: CHEMISTRY_CONFIG,
    SubjectType.BIOLOGY: BIOLOGY_CONFIG,
    SubjectType.MATHEMATICS: MATHEMATICS_CONFIG,
    SubjectType.GENERIC: GENERIC_CONFIG,  # Fallback for unknown subjects
}


# ============================================================================
# SUBJECT AUTO-DETECTION
# ============================================================================

class SubjectDetector:
    """
    Auto-detect academic subject from document content

    Strategy:
    1. Extract text from first 3 pages
    2. Score each subject based on:
       - Keyword frequency (×2 weight)
       - Terminology patterns (×5 weight)
       - Number indicators (×1 weight)
    3. Return highest-scoring subject
    4. Fall back to GENERIC if no clear winner
    """

    def __init__(self):
        self.configs = SUBJECT_CONFIGS

    def detect_subject(self, first_pages_text: str) -> SubjectType:
        """
        Detect subject from first few pages of text

        Args:
            first_pages_text: Combined text from first 3 pages

        Returns:
            SubjectType enum
        """
        if not first_pages_text or len(first_pages_text) < 100:
            logger.warning("Insufficient text for subject detection, using GENERIC")
            return SubjectType.GENERIC

        # Normalize text for matching
        text_lower = first_pages_text.lower()

        # Score each subject
        scores = {}
        for subject_type, config in self.configs.items():
            score = self._calculate_subject_score(text_lower, config)
            scores[subject_type] = score
            logger.debug(f"Subject {subject_type.value}: score = {score:.2f}")

        # Find highest-scoring subject
        best_subject = max(scores, key=scores.get)
        best_score = scores[best_subject]

        # Require minimum confidence threshold
        MIN_CONFIDENCE = 10.0
        if best_score < MIN_CONFIDENCE:
            logger.warning(f"Low confidence ({best_score:.2f}), using GENERIC subject")
            return SubjectType.GENERIC

        logger.info(f"Detected subject: {best_subject.value} (score: {best_score:.2f})")
        return best_subject

    def _calculate_subject_score(self, text: str, config: SubjectConfig) -> float:
        """Calculate confidence score for a subject"""
        score = 0.0

        # 1. Keyword frequency (×2 weight)
        for keyword in config.case_study_keywords:
            count = text.count(keyword.lower())
            score += count * 2.0

        # 2. Terminology patterns (×5 weight) - most important
        for pattern in config.terminology_patterns:
            matches = re.findall(pattern, text, re.IGNORECASE)
            score += len(matches) * 5.0

        # 3. Number indicators (×1 weight)
        for indicator in config.number_indicators:
            # Escape special regex characters
            escaped = re.escape(indicator)
            matches = re.findall(escaped, text, re.IGNORECASE)
            score += len(matches) * 1.0

        return score

    def detect_from_pages(self, pages: List[Dict]) -> SubjectType:
        """
        Detect subject from list of page dictionaries

        Args:
            pages: List of page dicts with 'content_blocks' key

        Returns:
            SubjectType enum
        """
        # Extract text from first 3 pages
        first_pages_text = ""
        for page in pages[:3]:
            for block in page.get('content_blocks', []):
                if block.get('type') in ['paragraph', 'heading', 'title', 'subtitle']:
                    first_pages_text += block.get('text', '') + "\n"

        return self.detect_subject(first_pages_text)


# ============================================================================
# HELPER FUNCTIONS
# ============================================================================

def get_subject_config(subject_type: SubjectType) -> SubjectConfig:
    """
    Get configuration for a subject type

    Args:
        subject_type: SubjectType enum

    Returns:
        SubjectConfig for the subject (falls back to GENERIC_CONFIG if not found)
    """
    return SUBJECT_CONFIGS.get(subject_type, GENERIC_CONFIG)


def detect_subject_from_text(text: str) -> SubjectType:
    """
    Convenience function to detect subject from text

    Args:
        text: Text content to analyze

    Returns:
        SubjectType enum
    """
    detector = SubjectDetector()
    return detector.detect_subject(text)


if __name__ == "__main__":
    print("Subject Configuration System loaded successfully")
    print(f"Supported subjects: {[s.value for s in SubjectType]}")
    print(f"Configured subjects: {[s.value for s in SUBJECT_CONFIGS.keys()]}")
