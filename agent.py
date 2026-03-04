import google.generativeai as genai
import sys

# Configure the API key provided
api_key = "AIzaSyDQTV7JR-Nm34WMT835CKl9vxkWNZO4fqI"
genai.configure(api_key=api_key)

# Define the system instruction to force the conversion of unstructured data to structured JSON data
system_instruction = """
You are a highly capable AI agent that extracts structured data from unstructured text.
Your task is to analyze the input text, identify key entities, dates, numbers, and relationships, 
and output the result strictly as a structured JSON object. 
Do not include any conversational filler; only output the JSON.
"""

# Initialize the model with the system instruction
# gemini-2.5-flash is the recommended model for general text and reasoning tasks
model = genai.GenerativeModel(
    model_name='gemini-2.5-flash',
    system_instruction=system_instruction
)

def main():
    print("=========================================================")
    print(" Unstructured to Structured Data AI Agent ")
    print("=========================================================")
    print("Type your unstructured text below.")
    print("Type 'exit' or 'quit' to stop the program.\n")

    # Start a chat session to maintain context if needed
    chat = model.start_chat()

    while True:
        try:
            # Take input from the terminal
            user_input = input("\nEnter unstructured data:\n> ")
            
            # Check for exit commands
            if user_input.strip().lower() in ['exit', 'quit']:
                print("Exiting the AI Agent. Goodbye!")
                break
                
            if not user_input.strip():
                continue
                
            print("\nProcessing and converting to structured data...")
            
            # Send the input to the Gemini model
            response = chat.send_message(user_input)
            
            # Show output to the terminal
            print("\n--- Structured JSON Output ---")
            print(response.text)
            print("------------------------------\n")
            
        except KeyboardInterrupt:
            # Handle Ctrl+C gracefully
            print("\nExiting the AI Agent. Goodbye!")
            sys.exit(0)
        except Exception as e:
            print(f"\nAn error occurred: {e}")

if __name__ == "__main__":
    main()
