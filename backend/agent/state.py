from typing import TypedDict, Literal, Optional, Dict, Any

class AgentState(TypedDict):
    current_page: Literal["busDashboard", "manageRoute"]
    user_text: str
    selected_ids: Dict[str, Any]
    intent: str
    entities: Dict[str, Any]  # trip_id, path_id, route_id, vehicle_id, driver_id, stops[], shift_time, direction
    consequence_notes: Optional[str]
    awaiting_confirmation: bool
    confirmation_received: Optional[bool]  # True=yes, False=no, None=not yet
    action_result: Optional[Dict[str, Any]]
    final_response: Optional[str]
