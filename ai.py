import requests
import json
import os

OLLAMA_URL = os.environ.get(
    "OLLAMA_URL",
    "http://localhost:11434"
).rstrip("/") + "/api/chat"

MODEL_NAME = os.environ.get("MODEL_NAME", "qwen2.5:3b")

OLLAMA_API_KEY = os.environ.get("OLLAMA_API_KEY")

HEADERS = {}

if OLLAMA_API_KEY:
    HEADERS["Authorization"] = f"Bearer {OLLAMA_API_KEY}"

def analyze_resume(resume_text, user_goal):

    prompt = f"""
    You are a senior software engineer and professional hiring manager.

    Analyze the resume based on the user's career goal.

    Target Job Role:
    {user_goal}

    STRICT RULES:
    1. Extract only skills relevant to the target job role.
    2. Remove irrelevant tools and skills.
    3. Identify important skills missing from the resume.
    4. Create a roadmap only for missing skills.
    5. Generate interview questions related to the target role.
    6. Make the output different based on the user's goal.
    7. Never invent skills that are not present in the resume.

    Return valid JSON with exactly these keys:

    {{
        "skills": [],
        "missing_skills": [],
        "roadmap": [],
        "interview_questions": []
    }}

    Resume:
    {resume_text}
    """

    try:
        response = requests.post(
            OLLAMA_URL,
            headers=HEADERS,
            json={
                "model": MODEL_NAME,
                "messages": [
                    {
                        "role": "system",
                        "content": "You are a strict hiring manager. Return valid JSON only."
                    },
                    {
                        "role": "user",
                        "content": prompt
                    }
                ],
                "format": "json",
                "stream": False,
                "options": {
                "temperature": 0.2,
                "num_ctx": 2048,
                "num_predict": 500
}
            },
            timeout=600
        )

        response.raise_for_status()

        content = response.json()["message"]["content"]

        result = json.loads(content)

        for key in [
            "skills",
            "missing_skills",
            "roadmap",
            "interview_questions"
        ]:
            result.setdefault(key, [])

        return result

    except requests.exceptions.ConnectionError:
        return {
            "skills": [],
            "missing_skills": [],
            "roadmap": [],
            "interview_questions": [],
            "error": "Ollama is not running. Please start Ollama."
        }

    except Exception as e:
        return {
            "skills": [],
            "missing_skills": [],
            "roadmap": [],
            "interview_questions": [],
            "error": f"Error analyzing resume: {str(e)}"
        }