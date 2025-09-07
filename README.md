# FlowCode - No-Code/Low-Code Intelligent Workflow Builder

A web application that enables users to visually create and interact with intelligent workflows using drag-and-drop components for document processing, knowledge extraction, and AI-powered responses.

## 🚀 Features

- **Visual Workflow Builder**: Drag-and-drop interface using React Flow
- **Component Library**: Four core components for building intelligent workflows
- **Document Processing**: PDF text extraction and embedding generation
- **AI Integration**: Hugging Face models for embeddings and text generation
- **Vector Database**: ChromaDB for semantic search and context retrieval
- **Real-time Chat**: Interactive interface for workflow execution
- **Workflow Validation**: Built-in validation and error handling

## 🏗️ Architecture

```
Frontend (React + React Flow) ←→ Backend (FastAPI) ←→ Database (PostgreSQL)
                                    ↓
                              Vector Store (ChromaDB)
                                    ↓
                              AI Models (Hugging Face)
```

## 🧩 Core Components

1. **User Query Component**: Entry point for user queries
2. **KnowledgeBase Component**: Document processing and vector storage
3. **LLM Engine Component**: AI model integration and web search
4. **Output Component**: Chat interface and response display

## 🛠️ Tech Stack

- **Frontend**: React.js, React Flow, Tailwind CSS
- **Backend**: FastAPI, Python 3.8+
- **Database**: PostgreSQL
- **Vector Store**: ChromaDB
- **AI Models**: Hugging Face Transformers
- **Document Processing**: PyMuPDF
- **Web Search**: Custom web scraping

## 📋 Prerequisites

- Python 3.8+
- Node.js 16+
- PostgreSQL 12+
- Git

## 🚀 Quick Start

### 1. Clone and Setup

```bash
git clone <repository-url>
cd FLOW_CODE
```

### 2. Backend Setup

```bash
cd backend
python -m venv venv
# On Windows
venv\Scripts\activate
# On Unix/MacOS
source venv/bin/activate

pip install -r requirements.txt
```

### 3. Database Setup

```bash
# Create PostgreSQL database
createdb flowcode_db

# Set environment variables
cp .env.example .env
# Edit .env with your database credentials and Hugging Face API token
```

### 4. Frontend Setup

```bash
cd ../frontend
npm install
```

### 5. Run the Application

```bash
# Terminal 1 - Backend
cd backend
uvicorn main:app --reload

# Terminal 2 - Frontend
cd frontend
npm start
```

## 🔧 Configuration

### Environment Variables

Create a `.env` file in the backend directory:

```env
DATABASE_URL=postgresql://username:password@localhost:5432/flowcode_db
HUGGINGFACE_API_TOKEN=your_huggingface_token
CHROMA_PERSIST_DIRECTORY=./chroma_db
```

### Hugging Face Models

The application uses the following models by default:
- **Embeddings**: `sentence-transformers/all-MiniLM-L6-v2`
- **Text Generation**: `gpt2` or `microsoft/DialoGPT-medium`

## 📚 API Documentation

Once the backend is running, visit:
- **API Docs**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc

## 🎯 Usage

### Building Workflows

1. Drag components from the left panel onto the canvas
2. Connect components in logical order
3. Configure each component's settings
4. Validate and save the workflow

### Executing Workflows

1. Click "Chat with Stack" to open the chat interface
2. Enter your query
3. The system processes through your defined workflow
4. View the response in the chat

## 🔍 Component Configuration

### User Query Component
- No configuration required
- Automatically receives user input

### KnowledgeBase Component
- Document upload settings
- Chunk size configuration
- Embedding model selection

### LLM Engine Component
- Model selection
- Temperature and max length
- Web search integration
- Custom prompt templates

### Output Component
- Response formatting options
- Chat history settings

## 🧪 Testing

```bash
# Backend tests
cd backend
pytest

# Frontend tests
cd frontend
npm test
```

## 📁 Project Structure

```
FLOW_CODE/
├── backend/
│   ├── app/
│   │   ├── api/
│   │   ├── core/
│   │   ├── models/
│   │   ├── services/
│   │   └── utils/
│   ├── requirements.txt
│   ├── main.py
│   └── .env.example
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   ├── hooks/
│   │   ├── services/
│   │   └── utils/
│   ├── package.json
│   └── public/
├── database/
│   └── init.sql
└── README.md
```

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Commit your changes
4. Push to the branch
5. Create a Pull Request

## 📄 License

This project is licensed under the MIT License - see the LICENSE file for details.

## 🆘 Support

For support and questions:
- Create an issue in the repository
- Check the API documentation
- Review the component configuration guide

## 🔮 Future Enhancements

- Workflow templates and sharing
- Advanced component types
- Real-time collaboration
- Workflow versioning
- Advanced analytics and monitoring
- Multi-language support
