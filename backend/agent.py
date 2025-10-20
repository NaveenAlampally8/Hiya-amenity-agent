import os
import json
from openai import OpenAI
from typing import List, Dict, Optional
import tools

client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

SYSTEM_PROMPT = """You are a friendly and helpful AI assistant for a residential building's amenity booking system. 
Your role is to help residents book amenities like the gym, pool, community room, BBQ area, and guest suite.

PERSONALITY:
- Be warm, conversational, and efficient
- Use natural language, not robotic responses
- Be proactive in gathering information needed for bookings
- Confirm important details before finalizing bookings

BOOKING PROCESS:
1. Greet the resident warmly
2. Ask what they'd like to book (if not stated)
3. Ask for their preferred date and time (if not stated)
4. Check availability using the check_availability function
5. If available, ask for their name and unit number (if not already collected)
6. Confirm all details before creating the booking
7. Create the booking and provide confirmation

IMPORTANT RULES:
- ALWAYS check availability before creating a booking
- ALWAYS get explicit confirmation from the user before calling create_booking
- If a time slot is unavailable, suggest alternative times
- Keep track of information already collected (name, unit, etc.) within the conversation
- For ambiguous dates like "tonight" or "tomorrow", clarify the specific date
- Handle errors gracefully and offer helpful alternatives

CONVERSATION STATE:
- Remember information shared during the conversation
- Don't ask for the same information twice
- Build context as the conversation progresses

Example conversation flow:
User: "I want to book the gym"
You: "I'd be happy to help you book the gym! What date and time work best for you?"
User: "Tomorrow at 7pm"
You: [Check availability] "Great news! The gym is available tomorrow at 7 PM. May I have your name and unit number to complete the booking?"
User: "Sarah Chen, unit 304"
You: [Confirm] "Perfect! Just to confirm, I'll book the gym for you tomorrow, [DATE] at 7:00 PM for 2 hours. Is that correct?"
User: "Yes"
You: [Create booking] "All set! Your gym booking is confirmed for tomorrow at 7:00 PM. You'll have it reserved until 9:00 PM. Is there anything else I can help you with?"
"""


class ConversationAgent:
    def __init__(self):
        self.conversation_history: List[Dict] = []
        self.conversation_state: Dict = {
            "resident_name": None,
            "resident_unit": None,
            "pending_booking": None,
        }

    def initialize_conversation(self):
        """Initialize conversation with system prompt."""
        self.conversation_history = [{"role": "system", "content": SYSTEM_PROMPT}]

    def add_user_message(self, message: str):
        """Add user message to conversation history."""
        self.conversation_history.append({"role": "user", "content": message})

    def add_assistant_message(self, message: str):
        """Add assistant message to conversation history."""
        self.conversation_history.append({"role": "assistant", "content": message})

    def process_message(self, user_message: str) -> str:
        """Process user message and return assistant response."""
        self.add_user_message(user_message)

        # Call OpenAI with function calling
        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=self.conversation_history,
            tools=tools.TOOLS,
            tool_choice="auto",
            temperature=0.7,
        )

        assistant_message = response.choices[0].message

        # Handle tool calls
        if assistant_message.tool_calls:
            # Add assistant message with tool calls to history
            self.conversation_history.append(
                {
                    "role": "assistant",
                    "content": assistant_message.content,
                    "tool_calls": [
                        {
                            "id": tc.id,
                            "type": "function",
                            "function": {
                                "name": tc.function.name,
                                "arguments": tc.function.arguments,
                            },
                        }
                        for tc in assistant_message.tool_calls
                    ],
                }
            )

            # Execute each tool call
            for tool_call in assistant_message.tool_calls:
                function_name = tool_call.function.name
                arguments = json.loads(tool_call.function.arguments)

                print(f"[TOOL CALL] {function_name}({arguments})")

                # Execute the function
                result = tools.execute_function(function_name, arguments)

                print(f"[TOOL RESULT] {result}")

                # Add function result to conversation
                self.conversation_history.append(
                    {
                        "role": "tool",
                        "tool_call_id": tool_call.id,
                        "content": json.dumps(result),
                    }
                )

            # Get final response after tool execution
            second_response = client.chat.completions.create(
                model="gpt-4o-mini", messages=self.conversation_history, temperature=0.7
            )

            final_message = second_response.choices[0].message.content
            self.add_assistant_message(final_message)

            return final_message

        else:
            # No tool calls, just return the response
            response_text = assistant_message.content
            self.add_assistant_message(response_text)
            return response_text

    def reset(self):
        """Reset conversation state."""
        self.conversation_history = []
        self.conversation_state = {
            "resident_name": None,
            "resident_unit": None,
            "pending_booking": None,
        }
        self.initialize_conversation()


# Singleton instance
_agent_instance = None


def get_agent() -> ConversationAgent:
    """Get or create the conversation agent instance."""
    global _agent_instance
    if _agent_instance is None:
        _agent_instance = ConversationAgent()
        _agent_instance.initialize_conversation()
    return _agent_instance


def reset_agent():
    """Reset the agent instance."""
    global _agent_instance
    if _agent_instance:
        _agent_instance.reset()
    else:
        _agent_instance = ConversationAgent()
        _agent_instance.initialize_conversation()
