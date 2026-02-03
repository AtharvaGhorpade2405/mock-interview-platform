import os
from dotenv import load_dotenv
from groq import Groq
from app.utils.prompts import SYSTEM_PROMPT, GRADING_PROMPT
load_dotenv(override=True)

class LLMService:
    def __init__(self):
        self.client = Groq(api_key=os.getenv("GROQ_API_KEY"))
        self.history = []

    def initialize_session(self, interview_type: str):
        # Reset history
        self.history = [
            {"role": "system", "content": SYSTEM_PROMPT.format(interview_type=interview_type)}
        ]
        # Generate the first question
        initial_trigger = "Start the interview. Briefly introduce the case and ask the first question."
        response = self.get_response(initial_trigger, save_to_history=True, is_system_trigger=True)
        return response

    def get_response(self, user_input: str, save_to_history: bool = True, is_system_trigger: bool = False) -> str:
        if save_to_history and not is_system_trigger:
            self.history.append({"role": "user", "content": user_input})
        elif is_system_trigger:
            # Temporarily add system trigger to get the ball rolling, but don't store it as user chat
            pass

        completion = self.client.chat.completions.create(
            model="llama-3.3-70b-versatile", # Reliable high-intelligence model
            messages=self.history + ([{"role": "user", "content": user_input}] if is_system_trigger else []),
            temperature=0.6,
            max_tokens=400,
        )
        
        ai_response = completion.choices[0].message.content
        
        if save_to_history:
            self.history.append({"role": "assistant", "content": ai_response})
            
        return ai_response

    def grade_interview(self) -> str:
        transcript = "\n".join([f"{msg['role'].upper()}: {msg['content']}" for msg in self.history if msg['role'] != 'system'])
        messages = [
            {"role": "system", "content": GRADING_PROMPT},
            {"role": "user", "content": f"Grade this interview:\n{transcript}"}
        ]
        completion = self.client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=messages
        )
        return completion.choices[0].message.content