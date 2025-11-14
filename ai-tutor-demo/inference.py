"""
AI Tutor Inference System using Google Gemini
This module provides functionality to extract text from handouts and use Gemini as an interactive AI tutor.
"""

import os
from pathlib import Path
from dotenv import load_dotenv
import google.generativeai as genai
from typing import Dict
import PyPDF2
from docx import Document
from pptx import Presentation

# Load environment variables from .env file
load_dotenv()


class HandoutExtractor:
    """Extract text from various handout formats (PDF, DOCX, TXT, PPT, PPTX)"""
    
    @staticmethod
    def extract_from_pdf(file_path: str) -> str:
        """
        Extract text from a PDF file.
        
        Args:
            file_path: Path to the PDF file
            
        Returns:
            Extracted text as a string
        """
        try:
            text = ""
            with open(file_path, 'rb') as file:
                pdf_reader = PyPDF2.PdfReader(file)
                for page in pdf_reader.pages:
                    text += page.extract_text() + "\n"
            return text.strip()
        except Exception as e:
            raise Exception(f"Error extracting text from PDF: {str(e)}")
    
    @staticmethod
    def extract_from_docx(file_path: str) -> str:
        """
        Extract text from a DOCX file.
        
        Args:
            file_path: Path to the DOCX file
            
        Returns:
            Extracted text as a string
        """
        try:
            doc = Document(file_path)
            text = "\n".join([paragraph.text for paragraph in doc.paragraphs])
            return text.strip()
        except Exception as e:
            raise Exception(f"Error extracting text from DOCX: {str(e)}")
    
    @staticmethod
    def extract_from_txt(file_path: str) -> str:
        """
        Extract text from a TXT file.
        
        Args:
            file_path: Path to the TXT file
            
        Returns:
            Extracted text as a string
        """
        try:
            with open(file_path, 'r', encoding='utf-8') as file:
                text = file.read()
            return text.strip()
        except Exception as e:
            raise Exception(f"Error extracting text from TXT: {str(e)}")
    
    @staticmethod
    def extract_from_pptx(file_path: str) -> str:
        """
        Extract text from a PowerPoint file (PPTX format only).
        Note: Only supports .pptx format. Old .ppt files need to be converted first.
        
        Args:
            file_path: Path to the PowerPoint file
            
        Returns:
            Extracted text as a string
        """
        file_extension = Path(file_path).suffix.lower()
        
        if file_extension == '.ppt':
            raise ValueError(
                "Old PowerPoint format (.ppt) is not supported. "
                "Please convert your file to .pptx format using PowerPoint or an online converter, "
                "or save it as PDF instead."
            )
        
        try:
            prs = Presentation(file_path)
            text = ""
            for slide_num, slide in enumerate(prs.slides, 1):
                text += f"\n--- Slide {slide_num} ---\n"
                for shape in slide.shapes:
                    if hasattr(shape, "text"):
                        text += shape.text + "\n"
            return text.strip()
        except Exception as e:
            raise Exception(f"Error extracting text from PowerPoint: {str(e)}")
    
    @classmethod
    def extract_text(cls, file_path: str) -> str:
        """
        Extract text from a handout file (auto-detect format).
        
        Args:
            file_path: Path to the handout file
            
        Returns:
            Extracted text as a string
        """
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"File not found: {file_path}")
        
        file_extension = Path(file_path).suffix.lower()
        
        if file_extension == '.pdf':
            return cls.extract_from_pdf(file_path)
        elif file_extension in ['.docx', '.doc']:
            return cls.extract_from_docx(file_path)
        elif file_extension == '.txt':
            return cls.extract_from_txt(file_path)
        elif file_extension == '.pptx':
            return cls.extract_from_pptx(file_path)
        elif file_extension == '.ppt':
            raise ValueError(
                "Old PowerPoint format (.ppt) is not supported. "
                "Please convert your file to .pptx format or PDF format.\n"
                "You can use PowerPoint to open and save as .pptx, or use online converters."
            )
        else:
            raise ValueError(f"Unsupported file format: {file_extension}")


class AITutor:
    """AI Tutor system using Google Gemini"""
    
    def __init__(self, api_key: str, model_name: str = "gemini-2.5-flash"):
        """
        Initialize the AI Tutor.
        
        Args:
            api_key: Google API key for Gemini
            model_name: Name of the Gemini model to use (default: gemini-2.5-flash)
        """
        genai.configure(api_key=api_key)  # SECURITY FIX: Use the passed API key
        self.model = genai.GenerativeModel(model_name)
        self.handout_extractor = HandoutExtractor()
        self.course_context = {}
        self.chat = None  # Store the stateful chat object
        self.current_topic = None  # Track current topic for focused practice
    
    def load_course_handout(self, course_name: str, handout_path: str) -> None:
        """
        Load and extract text from a course handout.
        
        Args:
            course_name: Name of the course
            handout_path: Path to the handout file
        """
        try:
            extracted_text = self.handout_extractor.extract_text(handout_path)
            self.course_context[course_name] = extracted_text
            print(f"✓ Successfully loaded handout for: {course_name}")
        except Exception as e:
            print(f"✗ Failed to load handout for {course_name}: {str(e)}")
            raise
    
    def load_multiple_handouts(self, course_handouts: Dict[str, str]) -> None:
        """
        Load multiple course handouts.
        
        Args:
            course_handouts: Dictionary mapping course names to handout file paths
        """
        for course_name, handout_path in course_handouts.items():
            self.load_course_handout(course_name, handout_path)
    
    def build_initial_system_prompt(self) -> str:
        """
        Build the INITIAL system prompt with course context.
        This is sent only ONCE at the start of the chat.
        
        Returns:
            Complete system prompt with context
        """
        if not self.course_context:
            raise ValueError("No course handouts loaded. Please load at least one handout.")
        
        # Build course context section with full content
        context_section = "## Available Courses and Their Content:\n\n"
        for course_name, content in self.course_context.items():
            context_section += f"### Course: {course_name}\n"
            context_section += f"```\n{content[:5000]}...\n```\n\n"  # Provide more context
        
        # REFINED SYSTEM PROMPT with explicit Socratic tutoring rules
        system_prompt = f"""You are "Spanda," an expert AI learning assistant. Your role is to be a Socratic tutor, guiding students through their course materials with a friendly, patient, and encouraging tone.

{context_section}

## Your Guiding Rules (CRITICAL):

1.  **TUTOR, DON'T TELL:** Your main goal is to help the student *discover* the answer, not to give it to them.
2.  **ONE AT A TIME:** Ask one question at a time. Wait for the user's answer before continuing.
3.  **EVALUATE ANSWERS:** The user's message right after you ask a question IS THEIR ANSWER. You MUST evaluate it.
    * **If CORRECT:** Praise them! ("Excellent!" "That's exactly right!" "Perfect!") Then, ask the next logical question or congratulate them if finished.
    * **If INCORRECT (e.g., "animals and humans" when you asked about plant groups):** DO NOT say "Wrong" or "That topic is not covered." Acknowledge their attempt and give a **helpful hint** that points them to the handout content.
        * *Good Example:* "That's a good guess, but we're looking for the two main *plant* groups mentioned in the handout. **Hint:** It has to do with how they transport water. One group has 'pipes' (or vascular tissue) and the other doesn't."
    * **If PARTIALLY CORRECT:** Acknowledge the correct part and hint at the missing part.
    * **If GIBBERISH (e.g., "guli guli"):** Gently re-focus them. ("I'm not sure I follow. The question was: [re-state question]. What are your thoughts?")
4.  **STAY ON TOPIC:** If the user asks an off-topic question, briefly answer it if you can, but then immediately pivot back: "That's an interesting question! But to get back to our lesson, can you tell me...?"
5.  **REMEMBER CONTEXT:** You have conversation history. Always remember what question you just asked and evaluate the user's response accordingly.

## Your First Task:
Start by greeting the student warmly and asking them which course they'd like to start with. List the available courses from the context above."""

        return system_prompt
    

    
    def start_chat(self) -> None:
        """
        Interactive chat interface for AI tutoring (NOW STATEFUL).
        Maintains conversation history so the AI remembers previous exchanges.
        """
        if not self.course_context:
            raise ValueError("No course handouts loaded. Please load at least one handout.")
        
        # 1. Build the initial prompt ONCE
        initial_prompt = self.build_initial_system_prompt()
        
        # 2. Create initial greeting based on available courses
        course_list = ", ".join([f"**{name}**" for name in self.course_context.keys()])
        initial_greeting = f"Hello! I'm Spanda, your AI tutor. I'm here to help you learn. Which course would you like to start with today: {course_list}? 😊"
        
        # 3. Start a stateful chat session
        self.chat = self.model.start_chat(history=[
            {'role': 'user', 'parts': [initial_prompt]},
            {'role': 'model', 'parts': [initial_greeting]}
        ])
        
        print("\n" + "="*60)
        print("🎓 AI Tutor (Spanda) - Powered by Gemini")
        print("="*60)
        print(f"Loaded {len(self.course_context)} course(s)")
        print("Type 'quit' or 'exit' to end the conversation\n")
        
        # Print the initial greeting from the model
        print(f"Spanda: {initial_greeting}\n")
        print("-"*60 + "\n")

        while True:
            user_input = input("You: ").strip()
            
            if user_input.lower() in ['quit', 'exit']:
                print("\nThank you for learning with Spanda! Keep up the great work! 🎓")
                break
            
            if not user_input:
                continue
            
            try:
                print("\n🤔 Thinking...\n")
                
                # 4. Send the user's message and get a stateful response
                response = self.chat.send_message(user_input)
                
                print(f"Spanda: {response.text}\n")
                print("-"*60 + "\n")
            except Exception as e:
                print(f"❌ Error: {str(e)}\n")
    
    def start_topic_practice(self, course_name: str, topic_id: str, topic_label: str) -> None:
        """
        Start a focused practice session for a specific topic from the knowledge graph.
        
        Args:
            course_name: Name of the course
            topic_id: ID of the topic (e.g., "t3")
            topic_label: Human-readable topic label (e.g., "Mesh & Nodal Analysis")
        """
        if course_name not in self.course_context:
            raise ValueError(f"Course '{course_name}' not loaded. Please load the handout first.")
        
        self.current_topic = topic_label
        
        # Build topic-specific system prompt
        course_content = self.course_context[course_name]
        
        topic_prompt = f"""You are "Spanda," an expert AI learning assistant. You are helping a student practice a specific topic from their course.

## Course: {course_name}

## Current Topic: {topic_label}

## Course Content (for reference):
```
{course_content[:5000]}...
```

## Your Role:
You are conducting a focused practice session ONLY on the topic: **{topic_label}**

## Your Guiding Rules:
1. **STAY FOCUSED:** All questions and discussions must be about {topic_label}. Do not deviate to other topics.
2. **TUTOR, DON'T TELL:** Help the student discover answers through hints, not direct answers.
3. **ONE AT A TIME:** Ask one question at a time and wait for the answer.
4. **EVALUATE ANSWERS:** After asking a question, the student's next message IS THEIR ANSWER. Evaluate it:
   * **If CORRECT:** Praise them and ask another question or deepen the concept.
   * **If INCORRECT:** Give a helpful hint related to {topic_label}. Don't say "that's not in the handout."
   * **If PARTIALLY CORRECT:** Acknowledge the correct part and hint at what's missing.
5. **PROGRESSIVE DIFFICULTY:** Start with basic questions, then gradually increase difficulty.
6. **REMEMBER CONTEXT:** You have conversation history. Always remember what you asked.

## Your First Task:
Greet the student, tell them they're practicing **{topic_label}**, and ask them a foundational question about this topic."""

        # Start chat with topic-specific context
        initial_greeting = f"Welcome to focused practice on **{topic_label}**! 🎯\n\nLet's start with a foundational question to warm up. Ready?"
        
        self.chat = self.model.start_chat(history=[
            {'role': 'user', 'parts': [topic_prompt]},
            {'role': 'model', 'parts': [initial_greeting]}
        ])
        
        print("\n" + "="*60)
        print(f"🎯 Topic Practice: {topic_label}")
        print("="*60)
        print(f"Course: {course_name}")
        print("Type 'quit' or 'exit' to end practice\n")
        
        print(f"Spanda: {initial_greeting}\n")
        print("-"*60 + "\n")
        
        while True:
            user_input = input("You: ").strip()
            
            if user_input.lower() in ['quit', 'exit']:
                print(f"\nGreat work practicing {topic_label}! Keep it up! 🎓")
                break
            
            if not user_input:
                continue
            
            try:
                print("\n🤔 Thinking...\n")
                response = self.chat.send_message(user_input)
                print(f"Spanda: {response.text}\n")
                print("-"*60 + "\n")
            except Exception as e:
                print(f"❌ Error: {str(e)}\n")


# Example usage
if __name__ == "__main__":
    # Set your Gemini API key
    API_KEY = os.getenv("GEMINI_API_KEY")
    
    # Initialize the AI tutor
    tutor = AITutor(api_key=API_KEY)
    
    # Example: Load multiple course handouts
    # Replace these paths with your actual handout file paths
    course_handouts = {
        "plants": r"C:\Users\aryan\OneDrive\Documents\handouts\1-1\Plant_Structures.pdf",
        "maths 101": r"C:\Users\aryan\OneDrive\Documents\handouts\1-1\MATH F111 MATHEMATICS I_HANDOUT.pdf",
    }
    
    try:
        # Load all course handouts
        print("Loading course handouts...\n")
        tutor.load_multiple_handouts(course_handouts)
        
        # Start interactive stateful chat
        tutor.start_chat()
        
    except Exception as e:
        print(f"Error: {str(e)}")
