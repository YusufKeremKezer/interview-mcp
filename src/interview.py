import json
import logging

from fastmcp import FastMCP

from session import InterviewSessionManager

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

mcp = FastMCP("interview-mcp")
sessions = InterviewSessionManager()

@mcp.tool
async def get_or_create_question_pool(company: str, role: str, difficulty: str) -> str:
    """Start a new interview session.

    Researches the company and generates a pool of questions (or loads from cache).
    Returns a session_id, the first question, and the total question count.
    """
    session = sessions.create(company=company, role=role, difficulty=difficulty)
    result = await session.start()
    return json.dumps(result)


@mcp.tool
async def evaluate_answer(session_id: str, user_answer: str) -> str:
    """Evaluate an answer for the current interview question.

    Evaluates the answer against the correct answer and returns feedback
    including whether the answer is correct, key points, and explanation.
    """
    session = sessions.get(session_id)
    result = await session.evaluate(user_answer)
    return json.dumps(result)


@mcp.tool
async def next_question(session_id: str) -> str:
    """Advance to the next question from the pre-generated pool.

    Returns the next question instantly (no LLM cal l).
    Raises an error if all questions have been exhausted.
    """
    session = sessions.get(session_id)
    result = session.next_question()
    return json.dumps(result)


@mcp.tool
async def end_interview(session_id: str) -> str:
    """End the interview session and return a summary.

    Returns the full history of questions, answers, and evaluations.
    Cleans up the session from memory.
    """
    session = sessions.remove(session_id)
    return json.dumps(session.summary())


@mcp.tool
async def list_sessions() -> str:
    """List all active interview session IDs."""
    return json.dumps(sessions.list_active())

if __name__ == "__main__":
    mcp.run(transport="streamable-http", host="0.0.0.0", port=5537)