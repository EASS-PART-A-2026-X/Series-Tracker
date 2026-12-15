# Series Tracker — TV Series Watch Tracker

**Series Tracker** is a full-stack web application for tracking TV series and anime watch progress. Instead of keeping scattered notes about which season or episode you stopped on, the system centralizes your watchlist with structured metadata—title, genre, season, episode, watch status, and personal notes—and supports AI-assisted entry extraction from free text.

## Vision & Domain Model

1. **Structured Series Repository:** Stores and manages your TV series watchlist (`GET /series`, `POST /series`, `PATCH /series/{id}`, `DELETE /series/{id}`), tracking `title`, `genre`, `season`, `episode`, `status`, and `notes`.
2. **AI-Assisted Entry Extraction:** Converts unstructured text (such as personal reminders, messages, or watchlist notes) via `POST /series/from-text` and the AI service's `POST /extract` endpoint into validated, structured series records ready to be stored and queried.

## System Architecture

The application is built with strict service boundaries separating presentation, business logic/persistence, and AI extraction:

```text
Browser ──► Frontend (Streamlit :8501) ──HTTP──► Backend (FastAPI :8000) ──HTTP──► AI Service (FastAPI :8001)
                                                        │
                                                        ▼
                                                 SQLite Database
```
