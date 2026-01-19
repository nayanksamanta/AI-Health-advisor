"""
LangGraph workflow for hospital receptionist conversation flow
"""
from typing import TypedDict, Literal, Dict, Any, Optional
from langgraph.graph import StateGraph, END
import uuid
import requests
import os
from database import save_patient_data, get_conversation_state, update_conversation_state


# State definition
class ConversationState(TypedDict):
    conversation_id: str
    user_message: str
    ai_response: str
    ward: Optional[Literal["general_ward", "emergency_ward", "mental_health_ward"]]
    patient_name: Optional[str]
    patient_age: Optional[int]
    patient_query: Optional[str]
    current_node: str


def start_node(state: ConversationState) -> ConversationState:
    """Receive user input and forward to router"""
    return {
        **state,
        "current_node": "router"
    }


def router_node(state: ConversationState) -> ConversationState:
    """Classify intent into one of three wards"""
    message = state["user_message"].lower()
    
    # Emergency keywords
    emergency_keywords = ["emergency", "urgent", "accident", "injury", "bleeding", 
                         "chest pain", "heart attack", "stroke", "unconscious",
                         "severe pain", "trauma", "critical", "ambulance"]
    
    # Mental health keywords
    mental_health_keywords = ["depression", "anxiety", "mental health", "therapy",
                             "counseling", "psychiatric", "suicidal", "panic",
                             "stress", "emotional", "psychologist", "psychiatrist"]
    
    # Check for emergency
    if any(keyword in message for keyword in emergency_keywords):
        ward = "emergency_ward"
    # Check for mental health
    elif any(keyword in message for keyword in mental_health_keywords):
        ward = "mental_health_ward"
    # Default to general ward
    else:
        ward = "general_ward"
    
    return {
        **state,
        "ward": ward,
        "current_node": ward
    }


def general_ward_node(state: ConversationState) -> ConversationState:
    """Handle general ward conversation and collect patient data"""
    return ward_conversation_handler(state, "general_ward")


def emergency_ward_node(state: ConversationState) -> ConversationState:
    """Handle emergency ward conversation and collect patient data"""
    return ward_conversation_handler(state, "emergency_ward")


def mental_health_ward_node(state: ConversationState) -> ConversationState:
    """Handle mental health ward conversation and collect patient data"""
    return ward_conversation_handler(state, "mental_health_ward")


def extract_name(message: str) -> Optional[str]:
    """Extract patient name from message"""
    message_lower = message.lower()
    words = message.split()
    
    # Patterns: "name is John", "I'm John", "I am John", "John" (if short and name-like)
    patterns = [
        (["name", "is"], 2),
        (["i'm"], 1),
        (["i", "am"], 2),
        (["this", "is"], 2),
    ]
    
    for pattern, offset in patterns:
        for i in range(len(words) - offset + 1):
            if words[i:i+len(pattern)][0].lower() == pattern[0] and \
               (len(pattern) == 1 or words[i:i+len(pattern)][1].lower() == pattern[1]):
                if i + offset < len(words):
                    potential_name = words[i + offset].strip(".,!?;:")
                    # Check if it looks like a name (2+ chars, mostly letters)
                    if len(potential_name) >= 2 and potential_name.replace("'", "").replace("-", "").isalpha():
                        return potential_name
    
    # If message is short and looks like a name, use it
    if len(words) == 1 and words[0].strip(".,!?;:").isalpha() and len(words[0]) >= 2:
        return words[0].strip(".,!?;:")
    
    return None


def extract_age(message: str) -> Optional[int]:
    """Extract patient age from message"""
    message_lower = message.lower()
    words = message.split()
    
    # Patterns: "age 25", "25 years old", "25", "I'm 25"
    age_keywords = ["age", "years", "year", "old"]
    
    for keyword in age_keywords:
        for i, word in enumerate(words):
            if keyword in word.lower():
                # Check before keyword
                if i > 0:
                    try:
                        age = int(words[i-1].strip(".,!?;:"))
                        if 1 <= age <= 120:
                            return age
                    except:
                        pass
                # Check after keyword (for "age 25")
                if i + 1 < len(words):
                    try:
                        age = int(words[i+1].strip(".,!?;:"))
                        if 1 <= age <= 120:
                            return age
                    except:
                        pass
    
    # Check for standalone numbers that could be age
    for word in words:
        try:
            potential_age = int(word.strip(".,!?;:"))
            if 5 <= potential_age <= 120:
                return potential_age
        except:
            pass
    
    return None


def ward_conversation_handler(state: ConversationState, ward: str) -> ConversationState:
    """Generic handler for ward conversations - collects patient data"""
    patient_name = state.get("patient_name")
    patient_age = state.get("patient_age")
    patient_query = state.get("patient_query")
    user_message = state["user_message"].strip()
    
    # Extract information from current message if not already collected
    extracted_name = extract_name(user_message) if not patient_name else None
    extracted_age = extract_age(user_message) if not patient_age else None
    
    # Update with extracted values
    if extracted_name:
        patient_name = extracted_name
    if extracted_age:
        patient_age = extracted_age
    
    # Determine response based on what's missing
    response = ""
    ward_display = ward.replace("_", " ").title()
    
    if not patient_name:
        # First time or name not extracted - ask for name
        if not extracted_name:
            response = f"I'm routing you to the {ward_display}. Could you please provide your name?"
        else:
            patient_name = extracted_name
    
    elif patient_name and not patient_age:
        # Name exists but age missing - ask for age
        if not extracted_age:
            response = f"Thank you {patient_name}. Could you please provide your age?"
        else:
            patient_age = extracted_age
    
    elif patient_name and patient_age and not patient_query:
        # Name and age exist but query missing - use current message or ask for query
        # If message is substantial and not just a number/name, use it as query
        if len(user_message) > 5 and not user_message.lower().replace("years", "").replace("old", "").replace("age", "").strip().isdigit():
            # Don't use it if it's clearly just stating age/name again
            if not any(word.lower() in ["years", "old", "age"] for word in user_message.split()):
                patient_query = user_message
        
        if not patient_query:
            response = f"Thank you {patient_name} (age {patient_age}). Could you please describe your medical concern or query?"
    
    # All data collected - confirm and process
    if patient_name and patient_age and patient_query:
        response = f"Thank you {patient_name}. I've collected your information:\n- Name: {patient_name}\n- Age: {patient_age}\n- Query: {patient_query}\nYour information has been processed for the {ward_display}."
    
    # Update state
    updated_state = {
        **state,
        "patient_name": patient_name,
        "patient_age": patient_age,
        "patient_query": patient_query,
        "ai_response": response,
        "ward": ward
    }
    
    # If all data is collected, save to database and trigger webhook
    if updated_state.get("patient_name") and updated_state.get("patient_age") and updated_state.get("patient_query"):
        save_patient_data(
            conversation_id=state["conversation_id"],
            patient_name=updated_state["patient_name"],
            patient_age=updated_state["patient_age"],
            patient_query=updated_state["patient_query"],
            ward=ward
        )
        
        # Trigger webhook
        trigger_webhook(
            patient_name=updated_state["patient_name"],
            patient_age=updated_state["patient_age"],
            patient_query=updated_state["patient_query"],
            ward=ward
        )
    
    # Update conversation state in database
    update_conversation_state(
        conversation_id=state["conversation_id"],
        state_data=updated_state
    )
    
    return updated_state


def trigger_webhook(patient_name: str, patient_age: int, patient_query: str, ward: str):
    """Send patient data to webhook endpoint"""
    webhook_url = os.getenv("WEBHOOK_URL")
    if not webhook_url:
        print("Warning: WEBHOOK_URL not configured, skipping webhook")
        return
    
    # Convert ward name to format: general, emergency, mental_health
    ward_mapping = {
        "general_ward": "general",
        "emergency_ward": "emergency",
        "mental_health_ward": "mental_health"
    }
    ward_formatted = ward_mapping.get(ward, "general")
    
    payload = {
        "patient_name": patient_name,
        "patient_age": patient_age,
        "patient_query": patient_query,
        "ward": ward_formatted
    }
    
    try:
        response = requests.post(webhook_url, json=payload, timeout=10)
        response.raise_for_status()
        print(f"Webhook triggered successfully: {response.status_code}")
    except Exception as e:
        print(f"Webhook error: {str(e)}")


# Build the graph
def create_workflow_graph():
    """Create and compile the LangGraph workflow"""
    workflow = StateGraph(ConversationState)
    
    # Add nodes
    workflow.add_node("start", start_node)
    workflow.add_node("router", router_node)
    workflow.add_node("general_ward", general_ward_node)
    workflow.add_node("emergency_ward", emergency_ward_node)
    workflow.add_node("mental_health_ward", mental_health_ward_node)
    
    # Add edges
    workflow.set_entry_point("start")
    workflow.add_edge("start", "router")
    
    # Router routes to appropriate ward
    workflow.add_conditional_edges(
        "router",
        lambda state: state.get("ward", "general_ward"),
        {
            "general_ward": "general_ward",
            "emergency_ward": "emergency_ward",
            "mental_health_ward": "mental_health_ward"
        }
    )
    
    # All ward nodes end the flow
    workflow.add_edge("general_ward", END)
    workflow.add_edge("emergency_ward", END)
    workflow.add_edge("mental_health_ward", END)
    
    return workflow.compile()


# Global workflow instance
_workflow = None

def get_workflow():
    """Get or create workflow instance"""
    global _workflow
    if _workflow is None:
        _workflow = create_workflow_graph()
    return _workflow


def process_message(user_message: str, conversation_id: Optional[str] = None) -> Dict[str, Any]:
    """Process a user message through the workflow"""
    # Get or create conversation ID
    if not conversation_id:
        conversation_id = str(uuid.uuid4())
    
    # Get existing state or create new
    existing_state = get_conversation_state(conversation_id)
    
    if existing_state:
        state = ConversationState(
            conversation_id=conversation_id,
            user_message=user_message,
            ai_response="",
            ward=existing_state.get("ward"),
            patient_name=existing_state.get("patient_name"),
            patient_age=existing_state.get("patient_age"),
            patient_query=existing_state.get("patient_query"),
            current_node="router"
        )
    else:
        state = ConversationState(
            conversation_id=conversation_id,
            user_message=user_message,
            ai_response="",
            ward=None,
            patient_name=None,
            patient_age=None,
            patient_query=None,
            current_node="start"
        )
    
    # Run workflow
    workflow = get_workflow()
    result = workflow.invoke(state)
    
    return {
        "response": result["ai_response"],
        "conversation_id": result["conversation_id"],
        "ward": result.get("ward")
    }
