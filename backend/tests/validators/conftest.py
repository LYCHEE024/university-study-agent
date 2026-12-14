"""
Test fixtures and utilities for validator tests
"""

import pytest
from app.config.subject_config import (
    SubjectType, SubjectConfig, FINANCE_CONFIG, PHYSICS_CONFIG,
    CHEMISTRY_CONFIG, BIOLOGY_CONFIG, MATHEMATICS_CONFIG
)


@pytest.fixture
def finance_config():
    """Finance subject configuration"""
    return FINANCE_CONFIG


@pytest.fixture
def physics_config():
    """Physics subject configuration"""
    return PHYSICS_CONFIG


@pytest.fixture
def chemistry_config():
    """Chemistry subject configuration"""
    return CHEMISTRY_CONFIG


@pytest.fixture
def biology_config():
    """Biology subject configuration"""
    return BIOLOGY_CONFIG


@pytest.fixture
def mathematics_config():
    """Mathematics subject configuration"""
    return MATHEMATICS_CONFIG


@pytest.fixture
def sample_page_good():
    """Sample page with good content (no issues)"""
    return {
        'page_number': 5,
        'title': 'Net Present Value Analysis',
        'content': '''Net Present Value (NPV) is a fundamental concept in corporate finance.

According to page 3, the discount rate is 10%. Based on page 4, the initial investment is $100,000.

The NPV calculation follows this formula:
NPV = -Initial Investment + Sum of (Cash Flow / (1 + r)^t)

For this project:
- Year 0: -$100,000 (initial investment)
- Year 1: $30,000 cash inflow
- Year 2: $40,000 cash inflow
- Year 3: $50,000 cash inflow

NPV = -$100,000 + $30,000/1.1 + $40,000/1.21 + $50,000/1.331
NPV = -$100,000 + $27,273 + $33,058 + $37,565
NPV = -$2,104

The negative NPV indicates this project should be rejected.''',
        'images': [],
        'formulas': [],
        'technical_terms': ['NPV', 'discount rate', 'cash flow']
    }


@pytest.fixture
def sample_page_professor_impersonation():
    """Sample page with professor impersonation"""
    return {
        'page_number': 10,
        'title': 'Introduction to Finance',
        'content': '''I am Hardy Hulley, and welcome to my class on corporate finance.

Let me explain the concept of Net Present Value. As I mentioned in my previous lecture,
NPV is crucial for investment decisions.

We will study various valuation methods throughout this course.''',
        'images': [],
        'formulas': []
    }


@pytest.fixture
def sample_page_forward_referencing():
    """Sample page with forward-referencing"""
    return {
        'page_number': 15,
        'title': 'Cash Flow Analysis',
        'content': '''The initial cash flow is $100,000 as shown on this page.

However, according to page 20, the adjusted cash flow after considering erosion effects
is $85,000. Page 25 will show the final NPV calculation using this adjusted value.

Therefore, the project NPV is $15,000 as calculated on page 30.''',
        'images': [],
        'formulas': []
    }


@pytest.fixture
def sample_page_uncertain_tone():
    """Sample page with uncertain tone"""
    return {
        'page_number': 20,
        'title': 'Depreciation Analysis',
        'content': '''The depreciation amount might be $10,000 per year, or it could be $12,000.

This number possibly represents the straight-line depreciation. It might represent
the tax shield benefit, though it could also be something else.

Perhaps this is the EBIT adjustment, or maybe it's the working capital change.''',
        'images': [],
        'formulas': []
    }


@pytest.fixture
def sample_page_skipped_rows():
    """Sample page with skipped table rows"""
    return {
        'page_number': 25,
        'title': 'Financial Projections Table',
        'content': '''The table shows financial projections for 5 years:

Year 0: Initial investment of $100,000
Year 1: Revenue $50,000, Costs $20,000, Net $30,000
Year 2: Revenue $60,000, Costs $20,000, Net $40,000

The remaining years follow a similar calculation pattern. Other rows are similar.''',
        'images': [],
        'formulas': []
    }


@pytest.fixture
def sample_page_bad_analogy():
    """Sample page with bad analogy"""
    return {
        'page_number': 30,
        'title': 'Portfolio Returns',
        'content': '''Portfolio expected return is like calculating class average grades,
where each student's score is weighted by assignment weights.

If Student A scores 90% on homework (weight 30%) and Student B scores 80% on exams (weight 70%),
the portfolio return is calculated similarly.''',
        'images': [],
        'formulas': []
    }


@pytest.fixture
def sample_page_ai_markers():
    """Sample page with excessive AI markers"""
    return {
        'page_number': 35,
        'title': 'Investment Analysis',
        'content': '''**Net Present Value** is ***very important*** for **investment decisions**.

```python
def calculate_npv(cash_flows, discount_rate):
    return sum(cf / (1 + discount_rate)**t for t, cf in enumerate(cash_flows))
```

---

**Key Points**:
- ***NPV*** is **critical**
- ***Discount rate*** affects **results**

---''',
        'images': [],
        'formulas': []
    }


@pytest.fixture
def sample_source_page():
    """Sample source page with OCR data"""
    return {
        'page_number': 5,
        'content_blocks': [
            {
                'type': 'paragraph',
                'text': 'Net Present Value Analysis'
            },
            {
                'type': 'image',
                'ocr_text': '''Initial Investment: $100,000
Year 1 Cash Flow: $30,000
Year 2 Cash Flow: $40,000
Year 3 Cash Flow: $50,000
Discount Rate: 10%
NPV: -$2,104'''
            },
            {
                'type': 'table',
                'table_data': {
                    'rows': [
                        ['Year', 'Cash Flow', 'PV'],
                        ['0', '-$100,000', '-$100,000'],
                        ['1', '$30,000', '$27,273'],
                        ['2', '$40,000', '$33,058'],
                        ['3', '$50,000', '$37,565']
                    ]
                },
                'markdown': '| Year | Cash Flow | PV |\n|------|-----------|----|\n| 0 | -$100,000 | -$100,000 |\n| 1 | $30,000 | $27,273 |\n| 2 | $40,000 | $33,058 |\n| 3 | $50,000 | $37,565 |'
            }
        ]
    }


@pytest.fixture
def all_source_pages():
    """All source pages for accuracy validation"""
    return [
        {
            'page_number': 1,
            'content_blocks': [
                {'type': 'paragraph', 'text': 'Course Introduction'}
            ]
        },
        {
            'page_number': 3,
            'content_blocks': [
                {'type': 'paragraph', 'text': 'Discount rate: 10%'}
            ]
        },
        {
            'page_number': 4,
            'content_blocks': [
                {'type': 'paragraph', 'text': 'Initial investment: $100,000'}
            ]
        },
        {
            'page_number': 5,
            'content_blocks': [
                {
                    'type': 'image',
                    'ocr_text': '''Year 1: $30,000
Year 2: $40,000
Year 3: $50,000
NPV: -$2,104'''
                }
            ]
        }
    ]
