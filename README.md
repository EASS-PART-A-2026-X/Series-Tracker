# Benefits Box — Personal Rights & Benefits Eligibility System

**Benefits Box** is a full-stack web application designed to help citizens discover and manage rights and benefits relevant to their personal profile (such as age and category of need). Instead of sifting through scattered regulations or unstructured policy texts, the system centralizes structured benefit rules—including category classification and minimum age eligibility (`min_age`)—laying the foundation for personalized eligibility matching.

## Vision & Domain Model

1. **Structured Rights & Benefits Repository (Current Release — EX2):** Stores and manages a clean catalog of citizen rights and benefits, each defined by a title, domain category, minimum age requirement, and eligibility details.
2. **AI-Assisted Rule Extraction:** Converts unstructured text (such as government notices, regulations, or benefit descriptions) into validated, structured benefit records ready to be stored and queried.
3. **Personalized Eligibility Checking (Roadmap — EX3):** Allows individuals to enter their personal details (age, status, and areas of interest) to match against stored eligibility criteria and identify which rights and benefits they qualify for.

## System Architecture

The application is built with strict service boundaries separating presentation, business logic/persistence, and AI extraction:

```text
Browser ──► Frontend (Streamlit :8501) ──HTTP──► Backend (FastAPI :8000) ──HTTP──► AI Service (FastAPI :8001)
                                                        │
                                                        ▼
                                                 SQLite Database
