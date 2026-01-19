# Hospital Receptionist AI Agent

A minimal AI-powered hospital receptionist system that understands patient queries, routes them to the correct ward, collects required patient details, and sends data via webhook.

## Features

- Natural language patient query processing
- Automatic ward classification (General, Emergency, Mental Health)
- Patient data collection (Name, Age, Query)
- Sequential clarification questions
- Supabase database integration
- Webhook notifications when data is complete

## Project Structure

```
HOSPITAL AGENT/
├── backend/
│   ├── main.py          # FastAPI application
│   ├── workflow.py      # LangGraph conversation flow
│   ├── database.py      # Supabase integration
│   └── requirements.txt
└── frontend/
    ├── src/
    │   ├── App.jsx      # React chat component
    │   ├── App.css
    │   ├── main.jsx
    │   └── index.css
    ├── package.json
    └── vite.config.js
```

## Setup Instructions

### Backend Setup

1. Navigate to backend directory:
```bash
cd backend
```

2. Create virtual environment:
```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

3. Install dependencies:
```bash
pip install -r requirements.txt
```

4. Create `.env` file in backend directory:
```env
SUPABASE_URL=your_supabase_url_here
SUPABASE_KEY=your_supabase_key_here
WEBHOOK_URL=https://your-webhook-url.com/webhook
```

5. Set up Supabase tables:
   - Create a table `patients` with columns:
     - `conversation_id` (text)
     - `patient_name` (text)
     - `patient_age` (integer)
     - `patient_query` (text)
     - `ward` (text)
     - `created_at` (timestamp, default: now())
   
   - Create a table `conversations` with columns:
     - `conversation_id` (text, primary key)
     - `ward` (text)
     - `patient_name` (text)
     - `patient_age` (integer)
     - `patient_query` (text)
     - `state` (jsonb)
     - `updated_at` (timestamp, default: now())

6. Run backend:
```bash
python main.py
```

Backend runs on `http://localhost:8000`

### Frontend Setup

1. Navigate to frontend directory:
```bash
cd frontend
```

2. Install dependencies:
```bash
npm install
```

3. Run frontend:
```bash
npm run dev
```

Frontend runs on `http://localhost:5173`

## API Endpoints

### POST /chat

Process a patient query message.

**Request:**
```json
{
  "message": "I have chest pain",
  "conversation_id": "optional-existing-id"
}
```

**Response:**
```json
{
  "response": "I'm routing you to the Emergency Ward. Could you please provide your name?",
  "conversation_id": "uuid-here",
  "ward": "emergency_ward"
}
```

### GET /health

Health check endpoint.

**Response:**
```json
{
  "status": "healthy"
}
```

## Ward Classification

The system automatically routes queries based on keywords:

- **Emergency Ward**: emergency, urgent, accident, injury, bleeding, chest pain, heart attack, stroke, unconscious, severe pain, trauma, critical, ambulance
- **Mental Health Ward**: depression, anxiety, mental health, therapy, counseling, psychiatric, suicidal, panic, stress, emotional, psychologist, psychiatrist
- **General Ward**: All other queries

## Data Collection Flow

1. User sends query → System routes to appropriate ward
2. System asks for patient name (one at a time)
3. System asks for patient age
4. System asks for detailed query/concern
5. When all data collected → Save to Supabase → Trigger webhook

## Webhook Payload

When all patient data is collected, the system sends a POST request to `WEBHOOK_URL`:

```json
{
  "patient_name": "John Doe",
  "patient_age": 35,
  "patient_query": "I have chest pain",
  "ward": "emergency"
}
```

## Testing

1. Start backend: `cd backend && python main.py`
2. Start frontend: `cd frontend && npm run dev`
3. Open `http://localhost:5173` in browser
4. Send messages like:
   - "I have chest pain" → Emergency ward
   - "I need therapy" → Mental Health ward
   - "Regular checkup" → General ward

## Notes

- The system asks for information one field at a time
- Conversation state is persisted across messages using `conversation_id`
- Webhook only triggers when Name, Age, and Query are all collected
- Database operations continue even if webhook fails (error handling included)
