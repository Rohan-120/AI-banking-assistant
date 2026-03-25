# Setup Guide

## 1. Create the database

Use MySQL Workbench or the MySQL CLI and run:

```sql
CREATE DATABASE banking_assistant CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
```

## 2. Create and activate a virtual environment

Windows PowerShell:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
```

macOS or Linux:

```bash
python -m venv .venv
source .venv/bin/activate
```

## 3. Install dependencies

```bash
pip install -r requirements.txt
```

## 4. Configure environment variables

Create `.env` from the sample:

```powershell
Copy-Item .env.example .env
```

Update at least these values:

- `SECRET_KEY`
- `DATABASE_URL`
- `CORS_ORIGINS`
- `FRAUD_ALERT_THRESHOLD`

For local React development, include port `5173` in `CORS_ORIGINS`:

```env
CORS_ORIGINS=http://localhost:3000,http://127.0.0.1:3000,http://localhost:5173,http://127.0.0.1:5173
```

Example database URL:

```env
DATABASE_URL=mysql+pymysql://root:password@localhost:3306/banking_assistant
```

## 5. Run the project

Backend:

```bash
uvicorn backend.main:app --reload
```

Application URLs:

- API root: `http://127.0.0.1:8000/`
- Swagger UI: `http://127.0.0.1:8000/docs`
- ReDoc: `http://127.0.0.1:8000/redoc`

Frontend:

```powershell
cd frontend
Copy-Item .env.example .env
npm install
npm run dev
```

Frontend URL:

- Dashboard: `http://127.0.0.1:5173/`

## 6. Postman testing flow

1. Register a user with `/register`.
2. Copy the returned JWT token.
3. Add `Authorization: Bearer <token>` in Postman for protected routes.
4. Use the created account ID for `/balance`, `/deposit`, `/withdraw`, `/transfer`, and `/loan/apply`.
5. Use `/ask` for document-based banking questions.
6. Use `/voice-query` with a supported audio file.
7. Optionally test the same flows visually in the React frontend dashboard.

## 7. RAG document management

- Banking knowledge files live in `backend/rag/docs`.
- The system supports `.txt`, `.md`, and `.pdf` documents.
- If you change the documents and want a fresh index, delete `backend/rag/faiss_index` and restart the app.

## 8. Suggested demo script

1. Register a user with an opening balance.
2. Log in and show JWT-based authentication.
3. Check balance.
4. Deposit money.
5. Transfer a large amount and point out the fraud alert message.
6. Apply for a loan and show the eligibility calculation.
7. Ask a policy question through `/ask`.
8. Upload an audio file to `/voice-query`.
