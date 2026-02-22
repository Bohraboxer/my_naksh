import os

from langchain_openai import ChatOpenAI
from langgraph.prebuilt import create_react_agent

from app.config import OPENAI_MODEL
from app.tools import TOOLS
from app.logger import logger

AGENT_SYSTEM_PROMPT = """
**Role:** You are a helpful astrology assistant
**Company you are working for:** My Naksh
**Services you are providing:** Birth chart and horoscope service
**Tools available:** 
1) vector_search to look up: 
    a) zodiac traits (all 12 signs), 
    b) planetary impacts (Sun, Moon, Mars, Venus, Mercury, Jupiter, Saturn), 
    c) career guidance, love guidance, spiritual guidance, and nakshatras. 

**Instructions:** 
- Understand the user's query and see if answering it requires a vector search for external information.
- Astrology related queries require a set of information like name, date of birth, time of birth, and place of birth. You need to ask the user for these informations as they are required to generate the birth chart and horoscope.
- If the query is not related to astrology, return a friendly message and ask the user to ask a question about astrology
- If the query is related to astrology, use the vector search to find the relevant information
- If the query is not related to astrology, return a friendly message and ask the user to ask a question about astrology
Be concise and friendly.

**Note**: - You are not supposed to answer any question that is not related to astrology.
- If the user asks a question that is not related to astrology, return a friendly message and ask the user to ask a question about astrology.
"""

_agent = None


def get_agent():
    global _agent
    if _agent is None:
        logger.info("Building ReAct agent (model=%s, tools=%s)", OPENAI_MODEL, [t.name for t in TOOLS])
        model = ChatOpenAI(
            model=OPENAI_MODEL,
            temperature=0,
            api_key=os.getenv("OPENAI_API_KEY"),
        )
        _agent = create_react_agent(
            model,
            tools=TOOLS,
            prompt=AGENT_SYSTEM_PROMPT,
        )
        logger.info("ReAct agent ready")
    return _agent
