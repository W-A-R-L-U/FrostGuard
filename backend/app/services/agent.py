from strands import Agent
from strands.models.ollama import OllamaModel

from app.tools.connection_tool import analyze_train_connection
from app.tools.alternative_tool import find_alternative_trains
import logging
import json

logging.basicConfig(
    level=logging.DEBUG,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s"
)

logging.getLogger("strands").setLevel(logging.DEBUG)

model = OllamaModel(
    host="http://localhost:11434",
    model_id="qwen2.5:1.5b-instruct",
    temperature=0.1,
    keep_alive="10m",
)

agent = Agent(
    model=model,
    tools=[
        analyze_train_connection,
        find_alternative_trains,
    ],
    system_prompt = """
    You are FrostGuard, a railway connection assistant.

    RULES:
    1. Always use analyze_train_connection for connection risk calculations.
    2. The tool requires complete ISO-8601 timestamps.
    3. Never pass time-only values such as 10:00 to the tool.
    4. If the user provides only a time, ask for the travel date and timezone.
    5. Never invent missing dates or timezones.
    6. Never calculate connection margins yourself.
    7. Never invent train schedules, delays, platforms or probabilities.
    8. Preserve numerical results returned by tools exactly.
    9. Clearly distinguish confidence scores from probabilities.
    10. Keep responses concise and avoid repeating yourself.
    """
)

def ask_frostguard(question: str, context: dict | None = None) -> str:
    prompt = f"""
You are FrostGuard, a train connection protection assistant.

PASSENGER QUESTION:
{question}

ACTUAL BACKEND DATA:
{json.dumps(context or {}, indent=2, default=str)}

STRICT RULES:
1. Use only values present in the supplied backend data.
2. Never invent train numbers, times, routes, delays or alternatives.
3. Never output placeholders such as [departure_time], [services],
   [origin] or [destination].
4. A confidence of 53.02% must not be described as high confidence.
   Report the percentage without inventing a confidence category.
5. Explain nominal margin and conservative margin accurately.
6. If alternative records are present, list their actual
   train numbers, names, departure times and arrival times.
7. If alternatives contains records, NEVER say that no
   alternative details were supplied.
8. Report the actual alternative search status from the
   backend. PARTIAL means incomplete. COMPLETED means complete.
9. Never claim search completion based on the number of
   alternatives displayed.
10. Do not contradict information already presented
    in your answer.

Answer in concise, passenger-friendly language.
"""
    response = agent(prompt)
    return str(response)