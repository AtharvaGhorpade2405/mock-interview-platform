import os
from dotenv import load_dotenv
import random
from groq import Groq
from app.utils.questions import QUESTION_BANK
from app.utils.prompts import SYSTEM_PROMPT, GRADING_PROMPT
load_dotenv(override=True)

class LLMService:
    def __init__(self):
        self.client = Groq(api_key=os.getenv("GROQ_API_KEY"))
        self.history = []
        self.current_question = "" # Store specific question for grading

    def initialize_session(self, interview_type: str):
        # 1. Select a Random Question
        category_questions = QUESTION_BANK.get(interview_type, [])
        if category_questions:
            self.current_question = random.choice(category_questions)
        else:
            self.current_question = f"A generic {interview_type} case study."

        # 2. Inject Question into System Prompt
        formatted_system_prompt = SYSTEM_PROMPT.format(
            interview_type=interview_type,
            specific_question=self.current_question 
        )

        self.history = [
            {"role": "system", "content": formatted_system_prompt}
        ]
        
        # 3. Trigger the first message
        initial_trigger = f"Start the interview. The problem is: '{self.current_question}'. Introduce it briefly and ask the first question."
        response = self.get_response(initial_trigger, save_to_history=True, is_system_trigger=True)
        return response

    def get_response(self, user_input: str, save_to_history: bool = True, is_system_trigger: bool = False) -> str:
        if save_to_history and not is_system_trigger:
            self.history.append({"role": "user", "content": user_input})

        completion = self.client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=self.history + ([{"role": "user", "content": user_input}] if is_system_trigger else []),
            temperature=0.6,
            max_tokens=400,
        )
        
        ai_response = completion.choices[0].message.content
        
        if save_to_history:
            self.history.append({"role": "assistant", "content": ai_response})
            
        return ai_response

    def grade_interview(self) -> str:
        # Inject the specific question into grading context so the AI knows what to check for
        transcript = "\n".join([f"{msg['role'].upper()}: {msg['content']}" for msg in self.history if msg['role'] != 'system'])
        
        grading_instruction = GRADING_PROMPT.format(specific_question=self.current_question)
        
        messages = [
            {"role": "system", "content": grading_instruction},
            {"role": "user", "content": f"Grade this interview based on the problem statement.\n\nTRANSCRIPT:\n{transcript}"}
        ]
        
        completion = self.client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=messages
        )
        return completion.choices[0].message.content