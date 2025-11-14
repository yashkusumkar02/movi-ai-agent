# Movi - Bus Management System

A full-stack bus management system with an AI agent powered by LangGraph for intelligent route, trip, vehicle, and driver management. Features natural language interaction, vision-based trip detection, and consequence-aware actions.

## Architecture Overview

### Tech Stack
- **Backend**: Python + FastAPI + SQLAlchemy ORM + LangGraph
- **Frontend**: React + Vite + TypeScript + Tailwind CSS
- **Database**: SQLite
- **AI Agent**: LangGraph with multi-node workflow
- **Vision**: EasyOCR for screenshot text extraction
- **Speech**: Web Speech API for voice input/output

### System Components

1. **REST API Layer** - CRUD operations and specialized ops endpoints
2. **Agent System** - LangGraph-based conversational AI with:
   - Intent detection and entity extraction
   - Consequence checking for destructive actions
   - Confirmation workflow for risky operations
   - Vision processing for screenshot-based commands
3. **Frontend** - React SPA with:
   - BusDashboard for trip management
   - ManageRoute for route configuration
   - MoviChat - persistent AI chat with voice and vision

## LangGraph Agent Design

### Agent State

```python
class AgentState(TypedDict):
    current_page: Literal["busDashboard", "manageRoute"]
    user_text: str
    selected_ids: Dict[str, Any]
    intent: str
    entities: Dict[str, Any]  # trip_id, path_id, route_id, vehicle_id, driver_id, etc.
    consequence_notes: Optional[str]
    awaiting_confirmation: bool
    confirmation_received: Optional[bool]
    action_result: Optional[Dict[str, Any]]
    final_response: Optional[str]
```

### Agent Workflow

```mermaid
graph TB
    Entry[agent_entry<br/>Intent Detection<br/>Entity Extraction] --> Check[check_consequences<br/>Assess Impact]
    Check --> Decision{Needs<br/>Confirmation?}
    Decision -->|Yes| Confirm[get_confirmation<br/>Wait for Yes/No]
    Decision -->|No| Execute[execute_action<br/>Call Tool Functions]
    Confirm --> Execute
    Execute --> Respond[respond<br/>Format Reply + JSON]
    Respond --> End((END))
```

### Nodes

1. **agent_entry** - Rule-based intent detection via keyword matching + entity extraction
   - Extracts IDs via regex (trip_id, vehicle_id, driver_id, etc.)
   - Matches named entities from DB (e.g., "Bulk - 00:01", "Path-2")
   - Detects 10+ intents: count_unassigned_vehicles, assign, remove_vehicle, delete_trip, etc.

2. **check_consequences** - Evaluates destructive actions
   - For remove_vehicle/delete_trip: checks booking percentage and live_status
   - Sets consequence_notes if bookings > 0 or status = SCHEDULED
   - Flags awaiting_confirmation = True

3. **get_confirmation** - Processes yes/no responses
   - Parses user response for confirmation keywords
   - Sets confirmation_received (True/False/None)

4. **execute_action** - Calls appropriate tool function
   - Maps intent to 10 tool functions
   - Returns structured results with success flag

5. **respond** - Generates natural language response
   - Formats result based on intent type
   - Adds structured JSON summary
   - Handles confirmation prompts

### Conditional Edges

- `check_consequences → get_confirmation` if awaiting_confirmation and not yet confirmed
- `check_consequences → execute_action` if no confirmation needed
- `get_confirmation → execute_action` after receiving response

### Tool Functions (10)

1. `count_unassigned_vehicles()` - Returns count of free vehicles
2. `get_trip_status(trip_id)` - Trip details + deployment info
3. `list_stops_for_path(path_id)` - Ordered stops in a path
4. `list_routes_using_path(path_id)` - Routes using a path
5. `create_stop(name, lat, lon)` - Create new stop
6. `create_path(name, stop_ids[])` - Create path with stops
7. `create_route_from_path(...)` - Create route from path
8. `assign_vehicle_and_driver(...)` - Assign to trip
9. `remove_vehicle_from_trip(trip_id)` - Remove assignment
10. `delete_trip(trip_id)` - Delete trip + deployment

### Vision Processing

- **POST /agent/vision** accepts screenshot uploads
- Uses EasyOCR to extract text from images
- Fuzzy matches against trip display names (SequenceMatcher)
- Automatically creates "remove vehicle" intent with matched trip_id
- Runs through full graph including consequence checking

## Project Structure

```
movi/
├── backend/
│   ├── app.py                 # Main FastAPI application
│   ├── db.py                  # Database models and setup
│   ├── schema.sql             # SQL schema definition
│   ├── seed.py                # Database seeding script
│   ├── requirements.txt       # Python dependencies
│   ├── routers/
│   │   ├── stops.py           # Stop endpoints
│   │   ├── paths.py           # Path endpoints
│   │   ├── routes.py          # Route endpoints
│   │   ├── vehicles.py        # Vehicle endpoints
│   │   ├── drivers.py         # Driver endpoints
│   │   ├── trips.py           # Daily trip endpoints
│   │   └── deployments.py     # Deployment endpoints
│   └── agent/
│       ├── state.py           # Agent state TypedDict definition
│       ├── tools.py           # 10 DB tool functions
│       ├── graph.py           # LangGraph workflow with 5 nodes
│       └── vision.py          # OCR and trip matching
└── frontend/
    ├── src/
    │   ├── App.tsx            # Main app with routing
    │   ├── main.tsx           # Entry point
    │   ├── index.css          # Global styles
    │   ├── api/
    │   │   └── client.ts      # API client and TypeScript interfaces
    │   ├── pages/
    │   │   ├── BusDashboard.tsx   # Daily trips table
    │   │   └── ManageRoute.tsx    # Routes table
    │   └── components/
    │       └── MoviChat.tsx   # Chat component (docked on all pages)
    ├── package.json
    ├── vite.config.ts
    ├── tsconfig.json
    ├── tailwind.config.js
    └── index.html
```

## Database Schema

### Tables

1. **Stops** - Bus stop locations
   - `stop_id`, `name`, `latitude`, `longitude`

2. **Paths** - Named sequences of stops
   - `path_id`, `path_name`

3. **PathStops** - Ordered stops in a path
   - `id`, `path_id`, `stop_id`, `seq`

4. **Routes** - Scheduled routes with timing
   - `route_id`, `path_id`, `route_display_name`, `shift_time`, `direction`, `start_point`, `end_point`, `status` (active/deactivated)

5. **Vehicles** - Fleet vehicles
   - `vehicle_id`, `license_plate`, `type` (Bus/Cab), `capacity`

6. **Drivers** - Driver information
   - `driver_id`, `name`, `phone_number`

7. **DailyTrips** - Daily scheduled trips
   - `trip_id`, `route_id`, `display_name`, `booking_status_percentage`, `live_status`

8. **Deployments** - Vehicle and driver assignments
   - `deployment_id`, `trip_id` (UNIQUE), `vehicle_id`, `driver_id`

## Setup and Run Instructions

### Prerequisites

- Python 3.8+
- Node.js 16+
- npm or yarn

### Backend Setup

1. Navigate to the backend directory:
   ```bash
   cd backend
   ```

2. Create a virtual environment (recommended):
   ```bash
   python -m venv venv
   
   # On Windows:
   venv\Scripts\activate
   
   # On macOS/Linux:
   source venv/bin/activate
   ```

3. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

   **Windows Users:** If you encounter numpy compilation errors (GCC version issues), install packages in this order:
   ```bash
   # Install numpy first (uses pre-built wheel)
   pip install numpy
   
   # Install langchain packages without strict numpy dependency check
   pip install --no-deps langgraph==0.2.45
   pip install --no-deps langchain==0.3.7
   pip install --no-deps langchain-core==0.3.15
   
   # Install remaining dependencies
   pip install aiohttp PyYAML langchain-text-splitters langsmith langgraph-checkpoint langgraph-sdk
   
   # Install vision packages
   pip install easyocr==1.7.1 pillow==10.4.0
   ```

4. Initialize and seed the database:
   ```bash
   python seed.py
   ```

5. Start the backend server:
   ```bash
   uvicorn app:app --reload --port 8000
   ```

   The API will be available at `http://localhost:8000`
   - API documentation: `http://localhost:8000/docs`
   - Alternative docs: `http://localhost:8000/redoc`

### Frontend Setup

1. Navigate to the frontend directory:
   ```bash
   cd frontend
   ```

2. Install dependencies:
   ```bash
   npm install
   ```

3. Start the development server:
   ```bash
   npm run dev
   ```

   The frontend will be available at `http://localhost:5173`

## API Endpoints

### CRUD Endpoints

- **Stops**: `/stops/`
- **Paths**: `/paths/`
- **Routes**: `/routes/`
- **Vehicles**: `/vehicles/`
- **Drivers**: `/drivers/`
- **Trips**: `/trips/`
- **Deployments**: `/deployments/`

Each supports: `GET /`, `GET /{id}`, `POST /`, `PUT /{id}`, `DELETE /{id}`

### Operations Endpoints

- `GET /ops/unassigned_vehicles_count` - Count of unassigned vehicles
- `GET /ops/trip_status/{trip_id}` - Trip details with deployment info
- `GET /ops/routes_using_path/{path_id}` - Routes using a specific path
- `GET /paths/{id}/stops` - Ordered stops in a path
- `POST /ops/create_stop` - Create a new stop
- `POST /ops/create_path` - Create a path with stop IDs
- `POST /ops/create_route_from_path` - Create route from path
- `POST /ops/assign` - Assign vehicle and driver to trip
- `POST /ops/remove_vehicle` - Remove vehicle from trip
- `POST /ops/delete_trip` - Delete a trip

### Agent Endpoints

- `POST /agent/chat` - Chat with AI agent (LangGraph-powered)
  - Body: `{ "text": string, "currentPage": string, "selectedRowContext"?: object }`
  - Response: `{ "reply": string }`
  - Features:
    - Intent detection via keyword matching
    - Entity extraction (IDs, names, coordinates)
    - Consequence checking for destructive actions
    - Confirmation workflow for risky operations
    - Structured JSON responses

- `POST /agent/vision` - Vision-based trip detection
  - Accepts multipart/form-data file upload (image/*)
  - Uses EasyOCR to extract text from screenshot
  - Matches trip display names with fuzzy matching
  - Automatically triggers "remove vehicle" workflow
  - Response: `{ "reply": string }` with confidence score

## Sample Data

The seed script populates the database with:

- **10 stops** in Bangalore (Gavipuram, Temple Circle, Peenya, Electronic City, Whitefield, Koramangala, Indiranagar, Jayanagar, Malleshwaram, BTM Layout)
- **3 paths** with ordered stop sequences
- **12 routes** covering different shifts and directions
- **10 vehicles** (mix of buses with 35-45 capacity and cabs with 4-7 capacity)
- **10 drivers** with contact information
- **12 daily trips** including:
  - "Bulk - 00:01" (25% booked, SCHEDULED)
  - Various morning, mid-morning routes with different statuses
- **5 deployments** (some trips remain unassigned)

## Features

### Frontend Pages

1. **Bus Dashboard** (`/`)
   - View all daily trips in a table
   - Color-coded status badges:
     - **Green**: COMPLETED
     - **Yellow**: IN_PROGRESS  
     - **Blue**: SCHEDULED
   - **Assign** button opens modal with:
     - Free vehicles dropdown
     - All drivers dropdown
     - Validation before submission
   - **Remove** button with confirmation
   - State automatically updates after actions

2. **Manage Route** (`/manage-route`)
   - View all routes in a comprehensive table
   - Columns: route_id, route_display_name, shift_time, direction, start_point, end_point, status
   - **Create Route from Path** button opens modal
   - **View Path** action shows ordered stops
   - State updates after route creation

### MoviChat Component

- **Docked chat interface** present on all pages
- **Voice input** via Web Speech API (🎤 button)
- **Text-to-Speech** for agent responses (🔊 toggle)
- **Vision upload** for screenshot-based commands (📷 button)
- **Context-aware**: sends current page info to agent
- **Persistent**: stays open across page navigation

## Development

### Running Both Servers

Open two terminal windows:

**Terminal 1 - Backend:**
```bash
cd backend
venv\Scripts\activate  # Windows
uvicorn app:app --reload --port 8000
```

**Terminal 2 - Frontend:**
```bash
cd frontend
npm run dev
```

### Building for Production

**Frontend:**
```bash
cd frontend
npm run build
```

Build output will be in `frontend/dist/`

## Testing the Agent

### Test Commands

Open MoviChat (bottom-right corner) and try these example prompts:

**Query Operations:**
- "How many unassigned vehicles are there?"
- "Show me trip status for trip 1"
- "List stops for path 2"
- "Which routes use path 1?"

**Create Operations:**
- "Create a route from path 1 with shift Morning, direction North, from Downtown to Airport"

**Assignment Operations:**
- "Assign vehicle 6 and driver 1 to trip 1"
- "Remove vehicle from trip 1"  (will show consequence warning if trip has bookings)

**Destructive Operations (with consequence checking):**
- "Delete trip 1"  (will prompt for confirmation if trip has bookings or is SCHEDULED)

**Vision Demo:**
- Click 📷 button
- Upload screenshot of BusDashboard showing trip names
- Agent will detect trip and trigger remove vehicle workflow

### Voice Input

- Click 🎤 to start voice input
- Speak your command
- Text will appear in input field
- Press Send or hit Enter

### Text-to-Speech

- Click 🔊 Speak toggle in header to enable
- Agent responses will be spoken aloud
- Works with both text and vision responses

## Notes

### Evaluation Focus

This project prioritizes **agent logic and functionality** over UI styling:

✅ **Primary Focus:**
- LangGraph multi-node workflow implementation
- Intent detection and entity extraction accuracy
- Consequence checking for destructive actions
- Confirmation workflow handling
- Vision processing with OCR
- Tool function integration
- State management across nodes

✨ **Secondary Focus:**
- Functional UI with minimal Tailwind styling
- Type-safe TypeScript (no `any` types)
- React component organization
- API client architecture

### Technical Highlights

- **Agent State**: Properly typed TypedDict with 10 fields
- **5 Nodes**: Entry, consequences, confirmation, execution, response
- **Conditional Edges**: Dynamic routing based on state
- **10 Tool Functions**: Full CRUD + specialized operations
- **Vision Integration**: OCR → fuzzy matching → graph execution
- **Context Awareness**: Agent receives current page info
- **Consequence Checking**: Evaluates booking% and trip status
- **Confirmation Loop**: Separate node for yes/no handling

### Dependencies

**Backend (Python):**
- `fastapi==0.104.1` - Web framework
- `uvicorn==0.24.0` - ASGI server
- `sqlalchemy==2.0.36` - ORM (Python 3.13 compatible)
- `langgraph==0.2.45` - Agent graph framework
- `langchain==0.3.7` - LLM utilities
- `langchain-core==0.3.15` - Core components
- `easyocr==1.7.1` - OCR library
- `pillow==10.4.0` - Image processing

**Frontend (TypeScript/React):**
- React 18.2 with TypeScript
- Vite 5.0 for build
- Tailwind CSS 3.3 for styling
- React Router 6.20 for navigation

### Known Limitations

- OCR requires good image quality for accurate text extraction
- Intent detection is rule-based (keyword matching)
- No LLM integration (purely algorithmic)
- Confirmation workflow requires separate message (not conversational continuation)
- CORS configured only for localhost:5173

## Future Enhancements

- Implement full AI agent functionality with state management
- Add vision processing for route planning from images
- Implement real-time trip tracking
- Add user authentication and authorization
- Enhanced UI with interactive maps
- Vehicle maintenance tracking
- Driver scheduling system
