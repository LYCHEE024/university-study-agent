# Summary: Big Data (2) - Applications in Finance

**Course:** FINC7054 Introduction to Modern Financial Technology
**Week:** 4
**Instructor:** LIN Yan
**Total Slides:** 57 slides
**Images Analyzed:** 104 images (55 with OCR-extracted text)

---

## 📋 Main Topics Covered

### 1. **Agenda - Big Data Applications**
The presentation covers four main areas:
- Characteristics of Big Data
- History of Big Data
- Technologies in Big Data
- Applications of Big Data (focus on finance)

---

## 🔬 Case Study: Google Flu Trend

### The Success Story (2009)

**Research:** Ginsberg et al., "Detecting influenza epidemics using search engine query data," *Nature* 457.7232 (2009): 1012-1014

**Problem:**
- CDC relies on physician visit data for flu tracking
- 1-2 weeks reporting lag
- Need for real-time surveillance

**Google's Approach:**
1. **Data Collection:**
   - Analyzed 50 million most common search queries in the US
   - Weekly counts for each query by state/region
   - Time series of query patterns

2. **Correlation Analysis:**
   - Compared search query patterns with CDC's ILI (influenza-like illness) data
   - Selected top 45 search terms most correlated with flu outbreaks
   - Built predictive models for each of 9 US surveillance regions

3. **Results:**
   - **Correlation of 0.96** on validation data (mid-Atlantic region)
   - **Real-time detection:** Could detect flu outbreaks 1-2 weeks earlier than CDC
   - Successfully predicted peak flu weeks during 2007-2008 season

**Key Achievement:** Demonstrated that big data from search queries could supplement traditional surveillance methods.

---

### The Dramatic Failure (2013-2015)

**What Went Wrong:**

**1. Major Prediction Errors:**
- **2009:** Underestimated H1N1 pandemic → Algorithm adjusted
- **2013:** Overestimated flu levels by **150%**
- **2015:** Google discontinued the service

**2. Big Data Hubris** (Lazer et al., *Science* 2014)
> "The implicit assumption that big data are a substitute for, rather than a supplement to, traditional data collection and analysis."

**Three Critical Problems:**

#### a) **Correlation ≠ Causation**
- Google Flu Trend found correlations, not causal relationships
- **No theoretical foundation** for why certain terms predicted flu
- **Spurious correlations:**
  - Found "high school basketball" correlated with flu
  - Similar to: ice cream sales → shark attacks
  - First letter of name → trading performance

#### b) **Algorithm Dynamics**
- Google's search algorithm constantly changes
- Changes affect:
  - Search results users see
  - User search behavior
  - The relationship between searches and flu rates
- **Endogenous system:** The prediction tool itself influenced user behavior
- Observer effect: Measuring changes what you're measuring

#### c) **Overfitting**
- Model picked up noise instead of signal
- Selected 45 terms from millions without knowing *why* they worked
- Couldn't distinguish between real patterns and random correlations
- When underlying relationships changed, model failed catastrophically

**Lessons Learned:**
- Big data should **supplement**, not **replace** traditional methods
- Need theoretical understanding, not just correlations
- Dynamic systems require constant validation
- Beware of spurious patterns in massive datasets

---

## 🏦 Big Data in Commercial Banks

### Key Application Areas

#### 1. **Marketing**
**Customer Segmentation:**
- Identify customer groups based on behavior, value, and potential
- Four-quadrant analysis:
  - **Type I:** Low value, low potential (minimal investment)
  - **Type II:** Low current value, high potential (increase investment)
  - **Type III:** High value, low growth potential (maintain loyalty)
  - **Type IV:** High value, high potential (priority development)

**Strategies:**
- **Cross-selling:** Selling additional products to existing customers
- **Up-selling:** Upgrading customers to premium products
- **Personalization:** Tailored product offerings based on data
- **Churn Prevention:** Retention strategies using predictive analytics

**Modern Trend:** Banks increasingly adopt tech company marketing techniques

#### 2. **Operations**
- **Customer Relationship Management (CRM):** Data-driven customer service
- **Channel Optimization:** Multi-channel banking experience
- **Dashboard Analytics:** Real-time operational oversight for management

**Example Dashboard Metrics:**
- Loan amount trends and growth rates
- Year-over-year comparisons
- Regional performance tracking
- Real-time KPI monitoring

#### 3. **Risk Control**
Three critical areas:

**a) Credit Scoring**
- Predictive models for creditworthiness
- Alternative data sources (beyond traditional credit scores)
- Real-time risk assessment

**b) Anti-Money Laundering (AML)**
- Transaction pattern analysis
- Suspicious activity detection
- Regulatory compliance monitoring

**c) Anti-Fraud**
- Real-time fraud detection
- Behavioral analysis
- Anomaly detection in transactions

---

## 📊 Key Statistics from Presentation

**Processing Results:**
- **Total Characters Extracted:** 30,941 characters
- **Text-only Content:** 16,566 characters
- **OCR-extracted Text:** 14,375 characters (from diagrams/images)
- **OCR Success Rate:** 52.9% (55 out of 104 images contained readable text)

**Content Breakdown:**
- Text items: 296
- Images: 104
- Tables: 2
- Slides with notes: 30

---

## 🎯 Key Takeaways

### 1. **Big Data is Powerful but Not Perfect**
- Google Flu Trend showed both the promise and peril of big data
- Initial success doesn't guarantee continued accuracy
- External validation and traditional methods remain essential

### 2. **Critical Success Factors**
✅ **Do:**
- Use big data as a **supplement** to traditional analysis
- Understand the **causal mechanisms**, not just correlations
- Continuously validate and update models
- Maintain theoretical foundations

❌ **Don't:**
- Replace traditional methods entirely
- Assume correlations are permanent
- Ignore algorithm and behavior dynamics
- Overfit to historical patterns

### 3. **Finance Applications are Mature**
Banks have successfully integrated big data across:
- Marketing and customer management
- Operational efficiency
- Risk management and fraud prevention

Unlike Google Flu Trend, these applications:
- Have theoretical foundations (finance theory)
- Use data as a supplement to traditional analysis
- Continuously validate against real outcomes
- Understand causal relationships

---

## 📚 Key References Cited

1. **Ginsberg et al. (2009)** - "Detecting influenza epidemics using search engine query data," *Nature* 457.7232: 1012-1014
   - Original Google Flu Trend success story

2. **Lazer et al. (2014)** - "The parable of Google Flu: traps in big data analysis," *Science* 343.6176: 1203-1205
   - Analysis of what went wrong
   - Introduced concept of "Big Data Hubris"

---

## 💡 Implications for Modern FinTech

**For AI and Machine Learning:**
- Same risks apply to modern AI models
- "Black box" models may find spurious correlations
- Need interpretability and theoretical grounding
- Continuous monitoring essential

**For Financial Institutions:**
- Big data is a critical competitive advantage
- Must be combined with domain expertise
- Regulatory compliance requires explainability
- Risk management demands causal understanding

**For Students/Practitioners:**
- Don't trust correlations blindly
- Always ask "why" not just "what"
- Validate continuously
- Combine data science with domain knowledge

---

*Summary generated from comprehensive OCR extraction of 57 slides, including analysis of 104 images with 55 successfully processed diagrams containing text.*
