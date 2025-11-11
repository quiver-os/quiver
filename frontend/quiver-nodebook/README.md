# Quiver Nodebook Frontend

Visual workflow editor for Quiver Nodebook built with React, TypeScript, and ReactFlow.

## Features

- 🎨 **Dark Theme** - Beautiful purple/cyan color scheme from Quiver's design system
- 📊 **ReactFlow Canvas** - Infinite canvas with zoom, pan, and minimap
- 🎯 **Node Library** - Categorized palette of available nodes (Math, Text, Logic, Data, Constants)
- ⚡ **Fast** - Built with Vite for instant HMR and fast builds
- 🎨 **Tailwind CSS** - Utility-first styling with Quiver color tokens

## Development

### Prerequisites

- Node.js 18+ and npm
- Backend API server running on http://localhost:8000

### Getting Started

```bash
# Install dependencies
npm install

# Start dev server (runs on http://localhost:5173)
npm run dev

# Build for production
npm run build

# Preview production build
npm run preview
```

### Running Backend + Frontend

In separate terminals:

```bash
# Terminal 1: Start backend API
cd /home/jane/Work/quiver
uv run uvicorn quiver.nodebook.server.api:app --reload

# Terminal 2: Start frontend
cd /home/jane/Work/quiver/frontend/quiver-nodebook
npm run dev
```

Then open http://localhost:5173

## Project Structure

```
src/
├── components/          # React components (future)
│   ├── Canvas/         # ReactFlow canvas components
│   ├── Palette/        # Node library sidebar
│   ├── Inspector/      # Node property editor
│   └── Toolbar/        # Toolbar components
├── hooks/              # Custom React hooks (future)
│   ├── useAvailableNodes.ts
│   ├── useWorkflow.ts
│   └── useExecute.ts
├── api/                # API client (future)
│   └── client.ts
├── types/              # TypeScript types (future)
│   └── workflow.ts
├── App.tsx             # Main application
├── index.css           # Global styles + Tailwind
└── main.tsx            # Entry point
```

## Color System

The UI uses Quiver's official color system defined in `tailwind.config.js`:

### Primary Colors
- **Purple** (#8B5CF6) - Primary brand color for buttons, accents, nodes
- **Cyan** (#06B6D4) - Secondary accent for data flow and connections

### Semantic Colors
- **Pure** (#059669) - Pure/functional operations (green)
- **Effectful** (#D97706) - Side-effecting operations (orange)
- **Types** (#3B82F6) - Type information (blue)

### Dark Mode (Primary Theme)
- Background: `#0F172A` (slate-950)
- Text: `#F1F5F9` (slate-50)
- Borders: `#334155` (slate-700)

## Next Steps

1. **Fetch Available Nodes** - Connect to `/api/nodes` to populate palette
2. **Drag & Drop** - Implement node dragging from palette to canvas
3. **Node Components** - Create custom node renderers with input/output handles
4. **Inspector Panel** - Build property editor for selected nodes
5. **Execute Workflow** - Serialize and POST to `/api/execute`
6. **Display Results** - Show execution results in a panel

## Tech Stack

- **React 18** - UI framework
- **TypeScript** - Type safety
- **Vite** - Build tool and dev server
- **ReactFlow** - Node-based UI framework
- **Tailwind CSS** - Utility-first styling
- **TanStack Query** - Data fetching and caching
- **Lucide React** - Icon library
- **Axios** - HTTP client

---

Built with ❤️ for the Quiver project
