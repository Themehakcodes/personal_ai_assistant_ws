# JARVIS-style AI Assistant
# Professional, efficient, and task-oriented

import os
import re
import random
from datetime import datetime

class ResponseGenerator:
    def __init__(self):
        self.mode = "fallback"
        self.generator = None
        self.user_name = "Mehak"
        self.assistant_name = "JARVIS"
        
        # JARVIS-style system prompt
        self.system_prompt = (
            "You are JARVIS, an advanced AI assistant. "
            "You are efficient, professional, and precise. "
            "Respond concisely with clear information. "
            "Use formal but friendly tone. "
            "Provide practical assistance and solutions. "
            "Focus on being helpful rather than conversational."
        )

        try:
            from transformers import pipeline
            
            model_options = [
                "microsoft/DialoGPT-medium",
                "EleutherAI/gpt-neo-125M",
                "microsoft/DialoGPT-small"
            ]
            
            for model_name in model_options:
                try:
                    print(f"🔄 Initializing JARVIS with {model_name}")
                    self.generator = pipeline(
                        "text-generation",
                        model=model_name,
                        device=-1
                    )
                    self.mode = "ai"
                    print(f"✅ JARVIS online with {model_name}")
                    break
                except Exception as e:
                    print(f"❌ {model_name} unavailable: {e}")
                    continue
                    
        except ImportError:
            print("⚠️ Transformers not available, running in basic mode")

    def generate(self, user_input: str, command_type: str = None) -> str:
        """Process user input and generate JARVIS-style response"""
        if not user_input or not user_input.strip():
            return "Ready to assist, Mehak."
        
        user_input = user_input.strip()
        
        # Analyze input type for better response
        input_category = self._analyze_input(user_input)
        
        # Try AI generation first
        if self.mode == "ai" and self.generator:
            ai_response = self._generate_jarvis_response(user_input, input_category)
            if ai_response and self._is_valid_response(ai_response):
                return ai_response
        
        # Fallback to JARVIS-style responses
        return self._jarvis_fallback(user_input, input_category)

    def _analyze_input(self, text: str) -> str:
        """Analyze what type of input this is"""
        text_lower = text.lower()
        
        if any(word in text_lower for word in ['hello', 'hi', 'hey', 'greetings']):
            return "greeting"
        elif any(word in text_lower for word in ['how are you', 'status', 'system']):
            return "status"
        elif any(word in text_lower for word in ['time', 'date', 'calendar']):
            return "time"
        elif any(word in text_lower for word in ['name', 'who are you', 'identify']):
            return "identity"
        elif any(word in text_lower for word in ['thank', 'thanks', 'appreciate']):
            return "gratitude"
        elif any(word in text_lower for word in ['help', 'assist', 'support']):
            return "help"
        elif '?' in text:
            return "query"
        else:
            return "command"

    def _generate_jarvis_response(self, user_input: str, category: str) -> str:
        """Generate JARVIS-style AI response"""
        try:
            # Context-aware prompt
            context_prompt = self._get_context_prompt(category)
            
            prompt = f"{self.system_prompt}\n{context_prompt}\n\nUser: {user_input}\nJARVIS:"
            
            result = self.generator(
                prompt,
                max_new_tokens=60,
                do_sample=True,
                temperature=0.3,  # Low temperature for consistent, professional responses
                top_p=0.8,
                repetition_penalty=1.8,
                num_return_sequences=1,
                pad_token_id=50256,
            )
            
            full_text = result[0].get("generated_text", "")
            response = self._extract_jarvis_response(full_text, prompt)
            
            return self._format_jarvis_response(response, category)
            
        except Exception as e:
            print(f"JARVIS AI error: {e}")
            return None

    def _get_context_prompt(self, category: str) -> str:
        """Get context-specific prompt instructions"""
        prompts = {
            "greeting": "Provide a professional greeting. Be concise.",
            "status": "Report system status briefly. Focus on readiness.",
            "time": "Provide current time/date information accurately.",
            "identity": "Identify yourself clearly and professionally.",
            "gratitude": "Acknowledge gratitude professionally.",
            "query": "Answer questions directly and informatively.",
            "help": "Offer specific, practical assistance.",
            "command": "Acknowledge and process the command efficiently."
        }
        return prompts.get(category, "Respond professionally and helpfully.")

    def _extract_jarvis_response(self, full_text: str, prompt: str) -> str:
        """Extract clean JARVIS response"""
        if prompt in full_text:
            response = full_text.replace(prompt, "").strip()
        else:
            response = full_text.strip()
        
        # Remove any prompt artifacts
        response = re.sub(r'(User|JARVIS|Assistant):.*$', '', response, flags=re.MULTILINE)
        response = re.sub(r'\s+', ' ', response).strip()
        
        return response

    def _format_jarvis_response(self, response: str, category: str) -> str:
        """Format response in JARVIS style"""
        if not response:
            return None
            
        # Ensure response starts professionally
        if not response[0].isupper():
            response = response.capitalize()
            
        # Add JARVIS-style elements based on category
        if category == "status":
            if not response.startswith(('System', 'All systems', 'I am')):
                response = f"All systems operational. {response}"
        elif category == "time":
            current_time = datetime.now().strftime("%H:%M")
            if "time" not in response.lower():
                response = f"Current time is {current_time}. {response}"
                
        return response

    def _is_valid_response(self, response: str) -> bool:
        """Validate JARVIS-style response"""
        if not response or len(response) < 2:
            return False
            
        # Check for professional tone (not too casual)
        casual_phrases = ['lol', 'haha', 'omg', 'hey there', 'buddy', 'pal']
        if any(phrase in response.lower() for phrase in casual_phrases):
            return False
            
        # Check for reasonable length
        if len(response) > 150:
            return False
            
        return True

    def _jarvis_fallback(self, user_input: str, category: str) -> str:
        """JARVIS-style fallback responses"""
        
        if category == "greeting":
            return random.choice([
                "Good day, Mehak. JARVIS is ready to assist you.",
                "Hello Mehak. Systems are operational and ready.",
                "Greetings. I am online and prepared to help."
            ])
            
        elif category == "status":
            return random.choice([
                "All systems operational. Ready for your commands, Mehak.",
                "System status: Optimal. I am functioning at full capacity.",
                "All systems nominal. How may I assist you?"
            ])
            
        elif category == "time":
            current_time = datetime.now().strftime("%H:%M")
            current_date = datetime.now().strftime("%B %d, %Y")
            return f"Current time is {current_time}. Date is {current_date}."
            
        elif category == "identity":
            return "I am JARVIS, your personal AI assistant. Designed to provide efficient support and assistance."
            
        elif category == "gratitude":
            return random.choice([
                "You're welcome, Mehak.",
                "Happy to be of service.",
                "At your service, as always."
            ])
            
        elif category == "help":
            return "I can assist with information retrieval, task management, calculations, and various other functions. What specific assistance do you require?"
            
        elif category == "query":
            # For questions, provide structured fallback
            if "name" in user_input.lower():
                return f"Your name is Mehak. How may I assist you further?"
            else:
                return random.choice([
                    "I understand your query. Please provide more specific details for precise assistance.",
                    "Acknowledged. I can help with that. What specific information do you need?",
                    "Query received. I am processing your request."
                ])
                
        else:  # command or general
            return random.choice([
                "Command acknowledged. Processing your request.",
                "Understood. I am on it.",
                "Acknowledged. Executing as requested."
            ])

    def system_report(self) -> str:
        """Generate system status report"""
        current_time = datetime.now().strftime("%H:%M:%S")
        return f"JARVIS System Report - Time: {current_time} - Status: Operational - User: {self.user_name}"


# Example usage and testing
if __name__ == "__main__":
    jarvis = JARVISAssistant()
    
    print("🤖 JARVIS Initialization Complete")
    print(jarvis.system_report())
    print("\n" + "="*50)
    
    # Test scenarios
    test_commands = [
        "Hello JARVIS",
        "System status",
        "What time is it?",
        "What's my name?",
        "Thank you for your help",
        "How do I improve my coding skills?",
        "Run system diagnostics",
        "What's the weather forecast?"
    ]
    
    for command in test_commands:
        print(f"\nMehak: {command}")
        response = jarvis.generate(command)
        print(f"JARVIS: {response}")