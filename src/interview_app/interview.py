import json
import logging

from fastmcp import FastMCP,Context

from .session import InterviewSessionManager

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

mcp = FastMCP("interview-mcp")
sessions = InterviewSessionManager()


@mcp.tool
async def prepare_question_pool(ctx: Context, company: str, role: str, difficulty: str) -> str:
    """Start a new interview session.

    Researches the company and generates a pool of questions (or loads from cache).
    Returns a session_id.
    """
    session = await sessions.create(ctx.session_id, company=company, role=role, difficulty=difficulty)
    result = await session.start()
    return json.dumps(result)


@mcp.tool
async def evaluate_answer(ctx: Context, user_answer: str, follow_up_question_user_answer: str) -> str:
    """Evaluate an answer for the current interview question and follow-up question.

    Evaluates the answer against the correct answer and returns feedback
    including whether the answer is correct, key points, and explanation.
    """
    session = sessions.get(ctx.session_id)
    result = await session.evaluate(user_answer, follow_up_question_user_answer)
    return json.dumps(result)


@mcp.tool
async def ask_follow_up_question(ctx: Context,user_answer: str, difficulty: str) -> str:
    session = sessions.get(ctx.session_id)
    return await session.ask_follow_up_question(user_answer, difficulty)

@mcp.tool
async def ask_next_question(ctx: Context) -> str:
    """Advance to the next question from the pre-generated pool.

    Returns the next question instantly (no LLM cal l).
    Raises an error if all questions have been exhausted.
    """
    session = sessions.get(ctx.session_id)
    result = await session.ask_question()
    return json.dumps(result)


@mcp.tool
async def end_interview(ctx: Context) -> str:
    """End the interview session and return a summary.

    Returns the full history of questions, answers, and evaluations.
    Cleans up the session from memory.
    """
    session = sessions.remove(ctx.session_id)
    return json.dumps(session.summary())


@mcp.tool
async def list_sessions() -> str:
    """List all active interview session IDs."""
    return json.dumps(sessions.list_active())

if __name__ == "__main__":
    mcp.run(transport="streamable-http", host="0.0.0.0", port=5537)