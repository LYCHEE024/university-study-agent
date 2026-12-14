# University Study Agent

An AI-powered study assistant for turning university course materials into structured learning guides. The project includes a FastAPI backend and a Next.js web app.

## Features

- Upload and process course documents and slide decks.
- Generate structured explanations and study materials with an LLM.
- Ask questions about uploaded material.
- Manage accounts, documents, and study progress.

## Project layout

```text
backend/    FastAPI application, processing services, and tests
frontend/   Next.js application
docs/       Project notes and implementation documentation
```

## Requirements

- Python 3.10+
- Node.js 18+
- PostgreSQL
- A DeepSeek API key for AI generation

## Run locally

### Backend

```bash
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

Edit `backend/.env` with your database URL, a strong `SECRET_KEY`, and your `DEEPSEEK_API_KEY`. Then start the API:

```bash
python -m app.main
```

The API and interactive documentation are available at `http://localhost:8000` and `http://localhost:8000/docs`.

### Frontend

In a second terminal:

```bash
cd frontend
npm ci
```

Create `frontend/.env.local` with the backend URL:

```dotenv
NEXT_PUBLIC_API_URL=http://localhost:8000
```

Then start the development server:

```bash
npm run dev
```

Open `http://localhost:3000` in your browser.

## Configuration and security

Use the example environment file as a template. Keep real API keys, database credentials, and signing secrets in local environment files or a secrets manager; do not commit them. Uploaded files and generated data are kept under `backend/data/` and are ignored by Git.

## Contributing

Bug reports and pull requests are welcome. Please avoid committing credentials, uploaded course materials, or generated user data.

## License

This project is licensed under the MIT License. See [LICENSE](LICENSE).
