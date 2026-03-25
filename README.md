# AI-Powered Banking Assistant using RAG, Voice Recognition, and Cloud Deployment

This project is a production-ready final-year college project built with FastAPI, SQLAlchemy, JWT authentication, semantic search, and voice-enabled banking Q&A.

## Highlights

- FastAPI backend with modular clean architecture
- React + Vite frontend dashboard for end-user interaction
- JWT authentication with bcrypt password hashing
- MySQL database models for users, accounts, transactions, and loans
- Banking APIs for balance check, deposit, withdrawal, transfer, transaction history, and loan processing
- Transaction audit logging and simple fraud detection for large transfers
- RAG pipeline using LangChain, HuggingFace embeddings, and FAISS
- Voice query API that converts speech to text and routes it through the RAG system
- AWS-ready configuration with `.env` support and RDS-friendly database settings

## Project Structure

```text
backend/
|-- auth/
|-- core/
|-- database/
|-- models/
|-- rag/
|-- routers/
|-- schemas/
|-- services/
|-- voice/
`-- main.py
frontend/
|-- src/
|-- index.html
|-- package.json
`-- vite.config.ts
docs/
|-- aws_deployment.md
|-- sample_requests.http
`-- setup_guide.md
```

## Quick Start

1. Create a virtual environment.
2. Install dependencies from `requirements.txt`.
3. Create a MySQL database named `banking_assistant`.
4. Copy `.env.example` to `.env` and update credentials.
5. Start the backend with `uvicorn backend.main:app --reload`.
6. Install frontend dependencies in `frontend/`.
7. Start the frontend with `npm run dev`.

Detailed instructions are in `docs/setup_guide.md`.

## Main APIs

- `POST /register`
- `POST /login`
- `GET /accounts`
- `GET /balance`
- `POST /deposit`
- `POST /withdraw`
- `POST /transfer`
- `GET /transactions`
- `POST /loan/eligibility`
- `POST /loan/apply`
- `POST /ask`
- `POST /voice-query`

## Frontend

- Frontend source lives in `frontend/`
- Default frontend URL: `http://127.0.0.1:5173`
- Configure the API base URL with `frontend/.env.example`
- The dashboard supports register, login, balance, deposit, withdraw, transfer, loan workflows, RAG questions, and voice upload

## RAG Notes

- Add `.txt`, `.md`, or `.pdf` files to `backend/rag/docs`.
- On first startup, the FAISS index is created automatically in `backend/rag/faiss_index`.
- The assistant answers from stored banking documents only.

## Voice Notes

- Upload WAV, AIFF, AIF, or FLAC files to `/voice-query`.
- The system transcribes speech and then sends the text to the RAG service.

## AWS Deployment

Step-by-step EC2, RDS, and production service instructions are available in `docs/aws_deployment.md`.
