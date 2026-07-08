import os
from dotenv import load_dotenv

from ibm_watsonx_ai import Credentials
from ibm_watsonx_ai.foundation_models import ModelInference
from ibm_watsonx_ai.metanames import GenTextParamsMetaNames as GenParams
import json

# -----------------------------
# Load Environment Variables
# -----------------------------
load_dotenv()

credentials = Credentials(
    api_key=os.getenv("IBM_API_KEY"),
    url=os.getenv("IBM_URL")
)

project_id = os.getenv("IBM_PROJECT_ID")

# -----------------------------
# Model Parameters
# -----------------------------
params = {
    GenParams.MAX_NEW_TOKENS: 2048,
    GenParams.MIN_NEW_TOKENS: 200,
    GenParams.TEMPERATURE: 0.3,
    GenParams.TOP_P: 0.9
}

# -----------------------------
# IBM Granite Model
# -----------------------------
model = ModelInference(
    model_id="ibm/granite-4-h-small",
    params={
        "temperature": 0.3,
        "max_tokens": 2048
    },
    credentials=credentials,
    project_id=project_id
)

# -----------------------------
# Generate Learning Plan
# -----------------------------
def generate_learning_plan(profile):

    messages = [
        {
            "role": "system",
            "content": """
You are NextStep AI.

Return ONLY valid JSON.

Never use markdown.
Never use ```.

Output format:

{
    "skill_gap": [],
    "roadmap": [
        {
            "week": 1,
            "topic": ""
        }
    ],
    "projects": [],
    "interview_questions": []
}
"""
        },
        {
            "role": "user",
            "content": f"""
Name: {profile['name']}

Skills: {profile['skills']}

Goal: {profile['role']}

Study Hours: {profile['hours']}
"""
        }
    ]

    response = model.chat(messages=messages)

    return response["choices"][0]["message"]["content"]

def generate_quiz(profile):

    messages = [
        {
            "role": "system",
            "content": """
You are an expert technical quiz generator.

Return ONLY valid JSON.

Do NOT use markdown.
Do NOT use ```.

Return exactly this format:

{
    "quiz":[
        {
            "question":"",

            "options":[
                "",
                "",
                "",
                ""
            ],

            "correct":"",

            "explanation":""
        }
    ]
}

Rules:

1. Generate exactly 10 questions.

2. Questions should match the student's career goal.

3. Each question must have exactly 4 options.

4. "correct" must contain the FULL correct option text.
Example:

"correct":"Hyper Text Markup Language"

NOT

"A"

NOT

"B"

5. explanation must always contain one short sentence.

6. JSON only.
"""
        },

        {
            "role":"user",

            "content":f"""

Student Skills:
{profile['skills']}

Career Goal:
{profile['role']}

Generate beginner level interview MCQs.

"""
        }
    ]

    response = model.chat(messages=messages)

    return response["choices"][0]["message"]["content"]
