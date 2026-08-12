# NovaAI Enterprise LLM Platform

Enterprise-grade AI chatbot platform powered by open-source LLMs (Llama 3, DeepSeek, Mistral, Qwen) with RAG (Retrieval Augmented Generation).

## Tech Stack

| Component | Technology |
|-----------|------------|
| Backend | Python 3.13 + Django 5.x |
| Framework | Django REST Framework |
| Database | MongoDB (djongo) |
| Auth | JWT (SimpleJWT) |
| AI | LangChain + Ollama/llama.cpp |
| Embeddings | BAAI/bge-large-en-v1.5 |
| Vector DB | ChromaDB |
| OCR | Tesseract + PyMuPDF |
| Queue | Celery + Redis |
| Deployment | Ubuntu VPS (Python + Redis + MongoDB) |

## Quick Start (Windows)

```bat
cd C:\Zayron\GIT\NovaAI
scripts\setup.bat
python manage.py runserver
```

## Quick Start (Linux/Mac)

```bash
cd /path/to/NovaAI
chmod +x scripts/setup.sh
./scripts/setup.sh
python manage.py runserver
```

## LLM Setup (Recommended: Ollama)

```bash
# Install Ollama: https://ollama.com
ollama pull llama3          # 4.7GB - fast
ollama pull llama3:70b      # 40GB  - best quality
ollama pull deepseek-r1     # reasoning model
ollama pull mistral         # lightweight
ollama pull qwen2.5         # multilingual
ollama serve
```

Set in `.env`:
```
OLLAMA_BASE_URL=http://localhost:11434
LLM_MODEL_NAME=llama3
```

## API Endpoints

### Authentication
| Method | URL | Description |
|--------|-----|-------------|
| POST | `/api/register/` | Register user |
| POST | `/api/login/` | Login |
| POST | `/api/logout/` | Logout |
| POST | `/api/refresh-token/` | Refresh JWT |
| POST | `/api/change-password/` | Change password |
| POST | `/api/password-reset/` | Request reset |
| POST | `/api/password-reset/confirm/` | Confirm reset |

### Chat
| Method | URL | Description |
|--------|-----|-------------|
| GET | `/api/chat/sessions/` | List sessions |
| POST | `/api/chat/sessions/` | Create session |
| GET | `/api/chat/sessions/{id}/` | Session detail + messages |
| POST | `/api/chat/send/` | Send message |
| GET | `/api/chat/sessions/{id}/export/` | Export chat |
| POST | `/api/chat/sessions/{id}/rename/` | Rename chat |

### Documents
| Method | URL | Description |
|--------|-----|-------------|
| GET | `/api/documents/` | List documents |
| POST | `/api/documents/` | Upload document |
| DELETE | `/api/documents/{id}/` | Delete document |
| POST | `/api/documents/{id}/reprocess/` | Reprocess |
| GET | `/api/documents/{id}/chunks/` | View chunks |

### AI
| Method | URL | Description |
|--------|-----|-------------|
| POST | `/api/ai/ask/` | Ask question (RAG) |
| POST | `/api/ai/summarize/` | Summarize text |
| POST | `/api/ai/translate/` | Translate text |
| POST | `/api/ai/explain/` | Explain text |
| POST | `/api/ai/rewrite/` | Rewrite text |

### Users / Admin
| Method | URL | Description |
|--------|-----|-------------|
| GET | `/api/users/me/` | Current user profile |
| GET | `/api/analytics/dashboard/` | Dashboard stats |
| GET | `/api/analytics/audit-logs/` | Audit trail |
| GET | `/api/keys/` | API keys |
| POST | `/api/keys/` | Create API key |

**API Docs:** http://localhost:8000/api/docs/

## Project Structure

```
NovaAI/
├── NovaAI/          # Django project config
│   ├── settings.py
│   ├── urls.py
│   └── celery.py
├── apps/
│   ├── authentication/  # JWT auth, password reset
│   ├── users/           # Custom user model, RBAC
│   ├── chatbot/         # Chat sessions & messages
│   ├── documents/       # Upload, OCR, chunking
│   ├── embeddings/      # ChromaDB vector store
│   ├── llm/             # LLM engine (Ollama/llama.cpp/HF)
│   ├── analytics/       # Dashboard, audit logs
│   ├── adminpanel/      # Admin endpoints
│   ├── notifications/   # User notifications
│   ├── api/             # API key management
│   └── common/          # Shared utilities
├── scripts/
│   ├── setup.sh
│   └── setup.bat
└── requirements.txt
```

## Supported Document Types

- **PDF** — with OCR fallback for scanned documents
- **Word** (.docx) — full text extraction
- **Excel** (.xlsx, .xls) — sheet-by-sheet extraction
- **Text** (.txt)
- **Images** (.png, .jpg, .jpeg) — OCR via Tesseract

Ideal for: URS documents, SOPs, user manuals, ISO documents, validation documents.

## Default Credentials

After setup:
- **Admin:** admin@novaai.com / Admin@123
- **API Docs:** http://localhost:8000/api/docs/
- **ReDoc:** http://localhost:8000/api/redoc/
