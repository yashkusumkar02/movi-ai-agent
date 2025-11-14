# Movi Demo Script (2-5 minutes)

This script demonstrates the key features of the Movi bus management system with its LangGraph-powered AI agent.

## Prerequisites

- Backend running on `http://localhost:8000`
- Frontend running on `http://localhost:5173`
- Database seeded with sample data (`python seed.py`)

## Demo Flow

### 1. ManageRoute - Create Route via AI Agent (60 seconds)

**Page:** Navigate to `/manage-route`

**Actions:**
1. Show existing routes table with all columns (route_id, route_display_name, shift_time, direction, start_point, end_point, status)
2. Click **MoviChat** button (bottom-right corner) to open chat

**AI Interaction:**
```
User: "Create a route from path 1 with shift Evening, direction South, from Airport to Downtown"
```

**Expected Response:**
```
Agent: "✅ Route 'Airport - Downtown (Evening)' created successfully (ID: 13). [Data: {...}]"
```

**Verification:**
- Route table automatically updates
- New route appears with ID 13
- Shows: "Airport - Downtown (Evening)", shift_time: "Evening", direction: "South"

**Key Points:**
- Agent extracts entities: path_id=1, shift_time, direction, start_point, end_point
- Calls `create_route_from_path()` tool
- Returns structured response with success confirmation

---

### 2. BusDashboard - Assign & Remove with Consequence Checking (90 seconds)

**Page:** Navigate to `/` (Bus Dashboard)

**Part A: Assign Vehicle**

**Actions:**
1. Find an unassigned trip (e.g., trip 7, 8, or 9)
2. Click **Assign** button for that trip
3. Modal opens showing:
   - **Vehicle dropdown**: Only free/unassigned vehicles (e.g., vehicles 6-10)
   - **Driver dropdown**: All available drivers
4. Select vehicle 6 and driver 1
5. Click **Assign**

**Expected Result:**
- Modal closes
- Trip row updates (now has assigned vehicle)
- Success feedback

**Part B: Remove Vehicle with Consequence Warning**

**AI Interaction via MoviChat:**
```
User: "Remove vehicle from trip 1"
```

**Expected Response (Consequence Warning):**
```
Agent: "⚠️ Warning: This trip has 25% bookings and status 'SCHEDULED'. Removing vehicle may affect service. Do you want to proceed? (yes/no)"
```

**Follow-up:**
```
User: "yes"
```

**Expected Response:**
```
Agent: "✅ Vehicle removed from trip. [Data: {...}]"
```

**Verification:**
- Trip 1 row updates (vehicle removed)
- Demonstrates consequence checking node in action

**Key Points:**
- `check_consequences` node evaluates booking_status_percentage
- Sets awaiting_confirmation = True
- `get_confirmation` node waits for user response
- Only proceeds after "yes" confirmation

---

### 3. Vision Upload Demo (60 seconds)

**Page:** Stay on Bus Dashboard (`/`)

**Setup:**
- Take a screenshot of the BusDashboard showing trip names (especially "Bulk - 00:01")
- Or use any screenshot with visible trip display names

**Actions:**
1. Open MoviChat if not already open
2. Click **📷 camera button** (next to microphone)
3. Select the screenshot file
4. Upload

**Expected Response:**
```
Agent: "📸 Detected trip: 'Bulk - 00:01' (confidence: 85%). ⚠️ Warning: This trip has 25% bookings and status 'SCHEDULED'. Removing vehicle may affect service. Do you want to proceed? (yes/no)"
```

**Key Points:**
- EasyOCR extracts text from image
- Fuzzy matching finds best trip match (SequenceMatcher)
- Shows confidence score
- Automatically creates "remove vehicle" intent
- Runs through full graph including consequence checking
- Vision seamlessly integrates with agent workflow

---

### 4. UI Context Awareness & Voice Demo (45 seconds)

**Part A: Context-Aware Queries**

**On ManageRoute page:**
```
User: "Which routes use path 1?"
```

**Expected Response:**
```
Agent: "Path 'Path-1' is used by 4 route(s): Gavipuram - Electronic City (Morning), Electronic City - Gavipuram (Morning), ..."
```

**On BusDashboard page:**
```
User: "How many unassigned vehicles are there?"
```

**Expected Response:**
```
Agent: "There are 5 unassigned vehicles."
```

**Part B: Voice Input & TTS**

**Actions:**
1. Click **🔊 Speak** toggle in chat header (turns green when enabled)
2. Click **🎤 microphone button**
3. Speak: "Show me trip status for trip 1"
4. Agent responds with text AND speaks the response

**Expected Response (both text and voice):**
```
Agent: "Trip 'Bulk - 00:01': 25% booked, status SCHEDULED, has vehicle assigned."
```

**Key Points:**
- Agent receives `currentPage` context in request
- Voice input uses Web Speech API (SpeechRecognition)
- TTS uses Web Speech API (SpeechSynthesis)
- All features work together seamlessly

---

## Key Demonstration Points

### 1. LangGraph Multi-Node Workflow
- **5 distinct nodes**: entry → consequences → confirmation → execution → respond
- **Conditional edges**: Dynamic routing based on state
- **State persistence**: All fields properly maintained across nodes

### 2. Consequence Checking
- Automatic evaluation of destructive actions
- Checks booking percentage and trip status
- Requires explicit confirmation for risky operations
- Prevents accidental data loss

### 3. Intent Detection & Entity Extraction
- **Rule-based matching**: 10+ intents recognized via keywords
- **Regex extraction**: IDs, coordinates, times, directions
- **DB lookup**: Matches named entities like "Bulk - 00:01"
- **Context-aware**: Uses currentPage for relevance

### 4. Vision Integration
- OCR text extraction with EasyOCR
- Fuzzy string matching (60% threshold)
- Seamless graph integration
- Confidence scores in response

### 5. Tool Function Architecture
- **10 specialized functions** mapped to intents
- Structured dict returns (success, data/error)
- Direct DB access via SQLAlchemy
- Transaction management with rollback

### 6. UI Features
- Real-time state updates after actions
- Modal forms with validation
- Voice input/output integration
- Image upload handling
- Type-safe TypeScript throughout

---

## Quick Test Scenarios

### Scenario 1: Complete Assignment Flow (30 seconds)
1. "How many unassigned vehicles?" → Shows count
2. Use UI to assign vehicle 6 to trip 7
3. "How many unassigned vehicles?" → Count decreased by 1

### Scenario 2: Consequence Workflow (30 seconds)
1. "Delete trip 1" → Warning + confirmation prompt
2. "no" → Action cancelled
3. "Delete trip 1" → Warning again
4. "yes" → Trip deleted successfully

### Scenario 3: Path Query (15 seconds)
1. Navigate to ManageRoute
2. "List stops for path 2"
3. Agent shows ordered list of stops with sequence numbers

---

## Talking Points for Evaluators

### Architecture Strengths
- **Proper graph structure**: Not just chained function calls
- **State-driven**: All nodes transform AgentState
- **Separation of concerns**: Each node has single responsibility
- **Conditional logic**: Dynamic edges based on state evaluation

### Agent Capabilities
- **No LLM required**: Algorithmic intent detection
- **Deterministic**: Same input = same output
- **Fast**: No API latency
- **Accurate**: Keyword matching + DB validation

### Production Considerations
- **Error handling**: Tools return success flags
- **Transaction safety**: DB rollbacks on failure
- **Type safety**: Strict TypeScript, typed Python
- **Extensibility**: Easy to add new intents/tools

### Evaluation Focus
This project prioritizes:
1. **Agent logic** > UI aesthetics
2. **Workflow correctness** > Feature breadth  
3. **State management** > Styling polish
4. **Tool integration** > Visual design

The LangGraph implementation demonstrates proper multi-agent architecture with consequence checking, confirmation workflows, and vision integration—all with clean, maintainable code.
