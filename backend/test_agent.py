from app.services.agent import ask_frostguard

question = """
A passenger is travelling from Station A to Station B.

First train:
Scheduled arrival: 2026-12-19T10:00:00+05:30
Reported delay: 35 minutes

Connecting train:
Scheduled departure: 2026-12-19T10:30:00+05:30

Minimum transfer time: 8 minutes.

First, assess the connection risk using the connection tool.

Then find alternatives using the alternative train tool.

The passenger's actual arrival time is 10:35.
Available services:

[
  {
    "train_number": "201",
    "train_name": "Coastal Express",
    "origin": "Station A",
    "destination": "Station B",
    "departure_time": "2026-12-19T11:00:00+05:30",
    "arrival_time": "2026-12-19T13:00:00+05:30"
  },
  {
    "train_number": "202",
    "train_name": "Intercity Express",
    "origin": "Station A",
    "destination": "Station B",
    "departure_time": "2026-12-19T12:00:00+05:30",
    "arrival_time": "2026-12-19T14:00:00+05:30"
  }
]

Explain the result using only the tool outputs.
Do not repeat your answer.
"""

print(ask_frostguard(question))