"""
Supabase database integration for storing patient data and conversation state
"""
from supabase import create_client, Client
from typing import Optional, Dict, Any
import os
from dotenv import load_dotenv

load_dotenv()

SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_KEY = os.getenv("SUPABASE_KEY")

_client: Optional[Client] = None


def get_client() -> Client:
    """Get or create Supabase client"""
    global _client
    if _client is None:
        if not SUPABASE_URL or not SUPABASE_KEY:
            raise ValueError("SUPABASE_URL and SUPABASE_KEY must be set in environment variables")
        _client = create_client(SUPABASE_URL, SUPABASE_KEY)
    return _client


def init_database():
    """Initialize database tables if they don't exist"""
    # Note: In production, you would create tables via Supabase migrations
    # For this implementation, we'll assume tables exist or handle errors gracefully
    pass


def save_patient_data(conversation_id: str, patient_name: str, patient_age: int, 
                     patient_query: str, ward: str):
    """Save patient data to Supabase"""
    try:
        client = get_client()
        data = {
            "conversation_id": conversation_id,
            "patient_name": patient_name,
            "patient_age": patient_age,
            "patient_query": patient_query,
            "ward": ward
        }
        result = client.table("patients").insert(data).execute()
        return result.data
    except Exception as e:
        print(f"Error saving patient data: {str(e)}")
        # Continue execution even if database fails
        return None


def get_conversation_state(conversation_id: str) -> Optional[Dict[str, Any]]:
    """Get conversation state from database"""
    try:
        client = get_client()
        result = client.table("conversations").select("*").eq("conversation_id", conversation_id).execute()
        if result.data and len(result.data) > 0:
            return result.data[0]
        return None
    except Exception as e:
        print(f"Error getting conversation state: {str(e)}")
        return None


def update_conversation_state(conversation_id: str, state_data: Dict[str, Any]):
    """Update or create conversation state in database"""
    try:
        client = get_client()
        # Check if conversation exists
        existing = get_conversation_state(conversation_id)
        
        state_record = {
            "conversation_id": conversation_id,
            "ward": state_data.get("ward"),
            "patient_name": state_data.get("patient_name"),
            "patient_age": state_data.get("patient_age"),
            "patient_query": state_data.get("patient_query"),
            "state": state_data
        }
        
        if existing:
            client.table("conversations").update(state_record).eq("conversation_id", conversation_id).execute()
        else:
            client.table("conversations").insert(state_record).execute()
    except Exception as e:
        print(f"Error updating conversation state: {str(e)}")
        # Continue execution even if database fails
