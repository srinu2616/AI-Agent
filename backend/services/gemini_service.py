import google.generativeai as genai
import json
import logging
from typing import Dict, Any, Optional

# Set up simple logging
logger = logging.getLogger(__name__)

# TODO: Move to .env for production
# Using the provided key for development per user instruction
API_KEY = "AIzaSyDQTV7JR-Nm34WMT835CKl9vxkWNZO4fqI"
genai.configure(api_key=API_KEY)

# We will use gemini-2.5-flash as the default choice
MODEL_NAME = 'gemini-2.5-flash'

def get_base_system_instruction(custom_schema: Optional[Dict[str, Any]] = None) -> str:
    """
    Constructs the system instruction for the Gemini model.
    If a custom_schema is provided, instructs the model to adhere to it.
    """
    base = (
        "You are a highly capable AI agent that extracts structured data from unstructured text. "
        "Your task is to analyze the input text, identify key entities, dates, numbers, and relationships, "
        "and output the result strictly as a structured JSON object. "
        "Do not include any conversational filler; only output the JSON. "
        "Include a 'confidence_score' object at the root of the JSON mapping each main key to a confidence level between 0.0 and 1.0."
    )
    
    if custom_schema:
        schema_json = json.dumps(custom_schema, indent=2)
        base += f"\n\nCRITICAL: You MUST strictly format your output according to this JSON Schema definition:\n{schema_json}"
        
    return base

import time

def process_text_with_gemini(text: str, custom_schema: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """
    Sends unstructured text to Gemini and returns parsed JSON.
    Includes exponential backoff for 429 Rate Limit (Quota Exceeded) errors.
    """
    max_retries = 3
    base_delay = 10 # seconds

    instruction = get_base_system_instruction(custom_schema)
    
    # Initialize the model with the system instruction
    model = genai.GenerativeModel(
        model_name=MODEL_NAME,
        system_instruction=instruction,
        generation_config=genai.types.GenerationConfig(
            response_mime_type="application/json",
        )
    )
    
    chat = model.start_chat()

    for attempt in range(max_retries):
        try:
            response = chat.send_message(text)
            
            # Parse the JSON string from the response
            try:
                return json.loads(response.text)
            except json.JSONDecodeError as decode_err:
                logger.error(f"Failed to decode JSON from model response: {response.text}")
                raise ValueError("Model returned invalid JSON format.") from decode_err
                
        except Exception as e:
            error_str = str(e).lower()
            if "429" in error_str or "quota" in error_str or "exhausted" in error_str:
                if attempt == max_retries - 1:
                    logger.error("Max retries hit for rate limiting.")
                    raise ValueError("API Rate Limit Exceeded: You have reached the Gemini Free Tier limit (15 requests/minute). Please wait 60 seconds and try processing fewer files at once.")
                
                sleep_time = base_delay * (attempt + 1)
                logger.warning(f"Rate limit hit. Retrying in {sleep_time} seconds... (Attempt {attempt+1}/{max_retries})")
                time.sleep(sleep_time)
            elif isinstance(e, ValueError):
                raise e # Re-raise known ValueErrors (like JSON decode)
            else:
                logger.error(f"Error processing text with Gemini: {e}")
                raise ValueError(f"AI Processing Error: {str(e)}")
