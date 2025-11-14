import re
from typing import Dict, Any, Literal
from langgraph.graph import StateGraph, END
from agent.state import AgentState
from agent import tools
from db import SessionLocal, DailyTrip, Route, Path

def agent_entry(state: AgentState) -> AgentState:
    """Basic rule-based intent and entity extraction"""
    user_text = state["user_text"].lower()
    intent = "unknown"
    entities = {}
    
    # Check if this is a confirmation response (yes/no)
    if any(word in user_text for word in ["yes", "confirm", "proceed", "ok", "sure"]):
        # This is a confirmation - check if we have a pending action
        if state.get("awaiting_confirmation"):
            state["confirmation_received"] = True
            return state
    elif any(word in user_text for word in ["no", "cancel", "abort", "stop", "nope"]):
        if state.get("awaiting_confirmation"):
            state["confirmation_received"] = False
            return state
    
    # Intent detection via keyword matching
    if any(kw in user_text for kw in ["unassigned vehicle", "available vehicle", "free vehicle", "how many vehicle"]):
        intent = "count_unassigned_vehicles"
    elif any(kw in user_text for kw in ["trip status", "status of trip", "check trip"]):
        intent = "get_trip_status"
    elif any(kw in user_text for kw in ["show stops", "list stops", "path stops", "view path"]):
        intent = "list_stops_for_path"
    elif any(kw in user_text for kw in ["routes using path", "routes for path", "which routes"]):
        intent = "list_routes_using_path"
    elif any(kw in user_text for kw in ["create stop", "add stop", "new stop"]):
        intent = "create_stop"
    elif any(kw in user_text for kw in ["create path", "add path", "new path"]):
        intent = "create_path"
    elif any(kw in user_text for kw in ["create route", "add route", "new route"]):
        intent = "create_route_from_path"
    elif any(kw in user_text for kw in ["assign", "assign vehicle", "assign driver"]):
        intent = "assign_vehicle_and_driver"
    elif any(kw in user_text for kw in ["remove vehicle", "unassign vehicle"]):
        intent = "remove_vehicle"
    elif any(kw in user_text for kw in ["delete trip", "remove trip"]):
        intent = "delete_trip"
    
    # Entity extraction using regex and DB lookup
    
    # Extract numeric IDs
    trip_match = re.search(r'trip[\s_-]?(\d+)', user_text)
    if trip_match:
        entities["trip_id"] = int(trip_match.group(1))
    
    path_match = re.search(r'path[\s_-]?(\d+)', user_text)
    if path_match:
        entities["path_id"] = int(path_match.group(1))
    
    route_match = re.search(r'route[\s_-]?(\d+)', user_text)
    if route_match:
        entities["route_id"] = int(route_match.group(1))
    
    vehicle_match = re.search(r'vehicle[\s_-]?(\d+)', user_text)
    if vehicle_match:
        entities["vehicle_id"] = int(vehicle_match.group(1))
    
    driver_match = re.search(r'driver[\s_-]?(\d+)', user_text)
    if driver_match:
        entities["driver_id"] = int(driver_match.group(1))
    
    # Extract named entities from DB (e.g., "Bulk - 00:01", "Path-2")
    db = SessionLocal()
    try:
        # Look for trip display names
        trips = db.query(DailyTrip).all()
        for trip in trips:
            if trip.display_name.lower() in user_text:
                entities["trip_id"] = trip.trip_id
                break
        
        # Look for path names
        paths = db.query(Path).all()
        for path in paths:
            if path.path_name.lower() in user_text:
                entities["path_id"] = path.path_id
                break
        
        # Look for route names
        routes = db.query(Route).all()
        for route in routes:
            if route.route_display_name.lower() in user_text:
                entities["route_id"] = route.route_id
                break
    finally:
        db.close()
    
    # Extract coordinates, shift times, directions
    lat_match = re.search(r'lat(?:itude)?[\s:=]?([\d.-]+)', user_text)
    lon_match = re.search(r'lon(?:gitude)?[\s:=]?([\d.-]+)', user_text)
    if lat_match:
        entities["latitude"] = float(lat_match.group(1))
    if lon_match:
        entities["longitude"] = float(lon_match.group(1))
    
    # Extract shift time
    shift_match = re.search(r'shift[\s_-]?time[\s:=]?([\w\s:-]+)', user_text)
    if shift_match:
        entities["shift_time"] = shift_match.group(1).strip()
    
    # Extract direction
    direction_match = re.search(r'direction[\s:=]?([\w]+)', user_text)
    if direction_match:
        entities["direction"] = direction_match.group(1).strip()
    
    state["intent"] = intent
    state["entities"] = entities
    state["confirmation_received"] = None
    
    return state

def check_consequences(state: AgentState) -> AgentState:
    """Check for consequences of destructive actions"""
    intent = state["intent"]
    entities = state["entities"]
    
    consequence_notes = None
    awaiting_confirmation = False
    
    if intent in ["remove_vehicle", "delete_trip"]:
        trip_id = entities.get("trip_id")
        if trip_id:
            result = tools.get_trip_status(trip_id)
            if result["success"]:
                has_deployment = result.get("has_deployment", False)
                
                # Check if there's actually a vehicle to remove
                if intent == "remove_vehicle" and not has_deployment:
                    # No vehicle assigned - skip to respond with error
                    state["action_result"] = {
                        "success": False,
                        "error": "This trip does not have a vehicle assigned."
                    }
                    state["awaiting_confirmation"] = False
                    return state
                
                booking_pct = result.get("booking_status_percentage", 0)
                live_status = result.get("live_status", "")
                
                if booking_pct > 0 or live_status == "SCHEDULED":
                    consequence_notes = f"⚠️ Warning: This trip has {booking_pct}% bookings and status '{live_status}'. "
                    if intent == "delete_trip":
                        consequence_notes += "Deleting will cancel all bookings."
                    else:
                        consequence_notes += "Removing vehicle may affect service."
                    awaiting_confirmation = True
    
    state["consequence_notes"] = consequence_notes
    state["awaiting_confirmation"] = awaiting_confirmation
    
    return state

def get_confirmation(state: AgentState) -> AgentState:
    """Process user confirmation (yes/no)"""
    user_text = state["user_text"].lower()
    
    # Check if this is a confirmation response
    if any(word in user_text for word in ["yes", "confirm", "proceed", "ok", "sure"]):
        state["confirmation_received"] = True
    elif any(word in user_text for word in ["no", "cancel", "abort", "stop"]):
        state["confirmation_received"] = False
    
    return state

def execute_action(state: AgentState) -> AgentState:
    """Execute the action based on intent and entities"""
    intent = state["intent"]
    entities = state["entities"]
    
    # Check if action was cancelled
    if state.get("confirmation_received") == False:
        state["action_result"] = {
            "success": False,
            "message": "Action cancelled by user."
        }
        return state
    
    result = None
    
    if intent == "count_unassigned_vehicles":
        result = tools.count_unassigned_vehicles()
    
    elif intent == "get_trip_status":
        trip_id = entities.get("trip_id")
        if trip_id:
            result = tools.get_trip_status(trip_id)
        else:
            result = {"success": False, "error": "No trip ID provided"}
    
    elif intent == "list_stops_for_path":
        path_id = entities.get("path_id")
        if path_id:
            result = tools.list_stops_for_path(path_id)
        else:
            result = {"success": False, "error": "No path ID provided"}
    
    elif intent == "list_routes_using_path":
        path_id = entities.get("path_id")
        if path_id:
            result = tools.list_routes_using_path(path_id)
        else:
            result = {"success": False, "error": "No path ID provided"}
    
    elif intent == "create_stop":
        name = entities.get("name")
        lat = entities.get("latitude")
        lon = entities.get("longitude")
        if name and lat and lon:
            result = tools.create_stop(name, lat, lon)
        else:
            result = {"success": False, "error": "Missing stop details (name, latitude, longitude)"}
    
    elif intent == "create_path":
        name = entities.get("name")
        stop_ids = entities.get("stop_ids", [])
        if name and stop_ids:
            result = tools.create_path(name, stop_ids)
        else:
            result = {"success": False, "error": "Missing path details (name, stop_ids)"}
    
    elif intent == "create_route_from_path":
        path_id = entities.get("path_id")
        shift_time = entities.get("shift_time")
        direction = entities.get("direction")
        start_point = entities.get("start_point")
        end_point = entities.get("end_point")
        if path_id and shift_time and direction and start_point and end_point:
            result = tools.create_route_from_path(path_id, shift_time, direction, start_point, end_point)
        else:
            result = {"success": False, "error": "Missing route details"}
    
    elif intent == "assign_vehicle_and_driver":
        trip_id = entities.get("trip_id")
        vehicle_id = entities.get("vehicle_id")
        driver_id = entities.get("driver_id")
        if trip_id and vehicle_id and driver_id:
            result = tools.assign_vehicle_and_driver(trip_id, vehicle_id, driver_id)
        else:
            result = {"success": False, "error": "Missing assignment details (trip_id, vehicle_id, driver_id)"}
    
    elif intent == "remove_vehicle":
        trip_id = entities.get("trip_id")
        if trip_id:
            result = tools.remove_vehicle_from_trip(trip_id)
        else:
            result = {"success": False, "error": "No trip ID provided"}
    
    elif intent == "delete_trip":
        trip_id = entities.get("trip_id")
        if trip_id:
            result = tools.delete_trip(trip_id)
        else:
            result = {"success": False, "error": "No trip ID provided"}
    
    else:
        result = {"success": False, "error": f"Unknown intent: {intent}"}
    
    state["action_result"] = result
    return state

def respond(state: AgentState) -> AgentState:
    """Generate natural language response with structured data"""
    intent = state["intent"]
    result = state.get("action_result") or {}
    consequence_notes = state.get("consequence_notes")
    awaiting_confirmation = state.get("awaiting_confirmation", False)
    
    # If awaiting confirmation and not yet received
    if awaiting_confirmation and state.get("confirmation_received") is None:
        response = (consequence_notes or "") + " Do you want to proceed? (yes/no)"
        state["final_response"] = response
        return state
    
    # Generate response based on result
    if not result.get("success", False):
        error = result.get("error", "Unknown error")
        response = f"Sorry, I couldn't complete that action. {error}"
    else:
        if intent == "count_unassigned_vehicles":
            count = result.get("unassigned_count", 0)
            response = f"There are {count} unassigned vehicles."
        
        elif intent == "get_trip_status":
            display_name = result.get("display_name", "")
            booking = result.get("booking_status_percentage", 0)
            status = result.get("live_status", "")
            has_dep = result.get("has_deployment", False)
            response = f"Trip '{display_name}': {booking}% booked, status {status}, {'has' if has_dep else 'no'} vehicle assigned."
        
        elif intent == "list_stops_for_path":
            path_name = result.get("path_name", "")
            stops = result.get("stops", [])
            stop_list = ", ".join([f"{s['seq']}. {s['name']}" for s in stops])
            response = f"Path '{path_name}' has {len(stops)} stops: {stop_list}"
        
        elif intent == "list_routes_using_path":
            path_name = result.get("path_name", "")
            routes = result.get("routes", [])
            route_list = ", ".join([r['route_display_name'] for r in routes])
            response = f"Path '{path_name}' is used by {len(routes)} route(s): {route_list}"
        
        elif intent == "create_stop":
            stop_name = result.get("name", "")
            response = f"✅ Stop '{stop_name}' created successfully (ID: {result.get('stop_id')})."
        
        elif intent == "create_path":
            path_name = result.get("path_name", "")
            response = f"✅ Path '{path_name}' created successfully (ID: {result.get('path_id')})."
        
        elif intent == "create_route_from_path":
            route_name = result.get("route_display_name", "")
            response = f"✅ Route '{route_name}' created successfully (ID: {result.get('route_id')})."
        
        elif intent == "assign_vehicle_and_driver":
            response = f"✅ Vehicle and driver assigned successfully."
        
        elif intent == "remove_vehicle":
            response = f"✅ Vehicle removed from trip."
        
        elif intent == "delete_trip":
            response = f"✅ Trip deleted successfully."
        
        else:
            response = f"Action completed: {result.get('message', 'Success')}"
    
    # Return only the natural language response (no JSON data appended)
    state["final_response"] = response
    return state

def should_get_confirmation(state: AgentState) -> Literal["get_confirmation", "execute_action"]:
    """Decide if we need confirmation"""
    if state.get("awaiting_confirmation") and state.get("confirmation_received") is None:
        return "get_confirmation"
    return "execute_action"

# Build the graph
workflow = StateGraph(AgentState)

# Add nodes
workflow.add_node("agent_entry", agent_entry)
workflow.add_node("check_consequences", check_consequences)
workflow.add_node("get_confirmation", get_confirmation)
workflow.add_node("execute_action", execute_action)
workflow.add_node("respond", respond)

# Add edges
workflow.set_entry_point("agent_entry")
workflow.add_edge("agent_entry", "check_consequences")
workflow.add_conditional_edges(
    "check_consequences",
    should_get_confirmation,
    {
        "get_confirmation": "get_confirmation",
        "execute_action": "execute_action"
    }
)
workflow.add_edge("get_confirmation", "execute_action")
workflow.add_edge("execute_action", "respond")
workflow.add_edge("respond", END)

# Compile the graph
agent_graph = workflow.compile()
