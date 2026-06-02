# 📊 Code Flowchart Generator

A web-based tool that automatically generates interactive flowcharts from source code. Supports **Python**, **C**, **C++**, and **Java**.

## Features

- 🖥️ **Code Editor** — Monaco Editor (VS Code engine) with syntax highlighting for all 4 languages
- 🔄 **Auto Parse** — Analyze control flow (if/else, for, while, switch) via tree-sitter AST
- 📈 **Interactive Flowchart** — React Flow-based visualization with drag, zoom, pan, minimap
- 🎨 **Visual Nodes** — Distinct shapes per node type:
  - 🟢 **Start** — Ellipse (green)
  - 🔴 **End** — Ellipse (red)
  - 🔵 **Process** — Rectangle (blue)
  - 🟠 **Decision** — Diamond (orange)
  - ⚪ **I/O** — Parallelogram (gray)
- 📤 **Export** — PNG, SVG, PDF one-click download
- 🌐 **Web UI** — Clean left-right split layout, dark toolbar

## Tech Stack

| Layer | Technology |
|-------|-----------|
| Frontend | React 19 + Vite + TypeScript |
| Code Editor | Monaco Editor (`@monaco-editor/react`) |
| Flowchart | React Flow (`@xyflow/react`) + dagre layout |
| Backend | Python FastAPI + uvicorn |
| Parsing | tree-sitter (4 languages) |

## Project Structure

```
e:\流程图ai项目\
├── frontend/                    # React + Vite + TypeScript
│   └── src/
│       ├── main.tsx             # Entry point
│       ├── App.tsx              # Main layout (split panels)
│       ├── App.css              # All styles
│       ├── types/index.ts       # TypeScript types + sample code
│       ├── api/index.ts         # Axios API client
│       └── components/
│           ├── CodeEditor.tsx   # Monaco Editor wrapper
│           ├── FlowchartView.tsx # React Flow + export buttons
│           └── Toolbar.tsx      # Language selector + Generate
├── backend/                     # Python FastAPI
│   ├── main.py                  # Server entry (CORS, routes)
│   ├── models.py                # Pydantic request/response models
│   └── parsers/
│       ├── base.py              # Common AST walker → flowchart
│       ├── python_parser.py     # Python via tree-sitter
│       ├── c_parser.py          # C via tree-sitter
│       ├── cpp_parser.py        # C++ via tree-sitter
│       └── java_parser.py       # Java via tree-sitter
└── README.md
```

## Getting Started

### Prerequisites

- Python 3.9+ with pip
- Node.js 18+ with npm

### 1. Install Backend

```bash
cd backend
pip install -r requirements.txt
```

### 2. Install Frontend

```bash
cd frontend
npm install
```

### 3. Run

**Terminal 1 — Backend:**
```bash
cd backend
uvicorn main:app --reload --port 8000
```

**Terminal 2 — Frontend:**
```bash
cd frontend
npm run dev
```

Open `http://localhost:5173` in your browser.

## Usage

1. Select a language tab (Python / C / C++ / Java)
2. Write or paste your code in the left editor
3. Click **⚡ Generate** to parse and render the flowchart
4. Drag nodes, zoom, pan the flowchart on the right
5. Click **🖼️ PNG** / **📐 SVG** / **📄 PDF** to export

## API

### `POST /api/parse`

Request:
```json
{
  "language": "python",
  "code": "def foo():\n  if x > 0:\n    print('yes')"
}
```

Response:
```json
{
  "success": true,
  "flowchart": {
    "nodes": [
      { "id": "n1", "type": "start", "label": "foo" },
      { "id": "n2", "type": "decision", "label": "if (x > 0)" },
      { "id": "n3", "type": "io", "label": "print('yes')" },
      { "id": "n4", "type": "end", "label": "return" }
    ],
    "edges": [
      { "id": "en1-n2", "source": "n1", "target": "n2" },
      { "id": "en2-n3", "source": "n2", "target": "n3" },
      { "id": "en3-n4", "source": "n3", "target": "n4" }
    ]
  },
  "error": null
}
```

## License

MIT
