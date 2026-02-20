import os
import litellm
from django.conf import settings

# Set the model as requested
MODEL_NAME = "gemini/gemini-2.5-pro"

def generate_response(messages, tools=None):
    """
    Generates a response from the LLM using litellm.
    
    Args:
        messages (list): A list of message dictionaries (role, content).
        tools (list, optional): A list of tool definitions.

    Returns:
        The response object from litellm.
    """
    try:
        # litellm will automatically look for GEMINI_API_KEY or GOOGLE_API_KEY in os.environ
        response = litellm.completion(
            model=MODEL_NAME,
            messages=messages,
            tools=tools,
        )
        return response
    except Exception as e:
        print(f"Error calling LLM: {e}")
        raise e
