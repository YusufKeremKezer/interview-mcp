from __future__ import annotations

import asyncio
import logging
from dataclasses import dataclass, field
from uuid import uuid4

from crewai import Crew, Process, Task

from agents import answer_evaluator, company_researcher, question_preparer
from database import fetch_questions, init_db, store_questions
from models import EvaluationResponse, QuestionAnswerPair, QuestionPool

logger = logging.getLogger(__name__)

BATCH_SIZE = 10


@dataclass
class InterviewSession:
    session_id: str
    company: str
    role: str
    difficulty: str
    _questions: list[QuestionAnswerPair] = field(default_factory=list)
    _question_index: int = 0
    current_question: QuestionAnswerPair | None = None
    history: list[dict] = field(default_factory=list)

    def __post_init__(self) -> None:
        self._research_task = Task(
            description=(
                "Research {company}'s technical hiring for {role} at {difficulty} level, "
                "focused on voice-only interview format.\n"
                "that require no coding or whiteboard.\n"
            ),
            agent=company_researcher,
            expected_output=(
                "A structured knowledge base containing verbal-friendly technical questions"
            ),
        )

        self._question_task = Task(
            description=(
                "Using the research, generate exactly {batch_size} voice-friendly interview "
                "questions with reference answers for a {role} at {difficulty} level.\n\n"
                "Requirements:\n"
                "- Questions must be answerable verbally — no coding, diagrams, or whiteboard\n"
                "- Each question covers a DIFFERENT topic\n"
            ),
            agent=question_preparer,
            expected_output=f"A pool of {BATCH_SIZE} voice-friendly interview questions with keyword-annotated reference answers",
            output_pydantic=QuestionPool,
            context=[self._research_task],
        )

        self._evaluation_task = Task(
            description=(
                "Evaluate the candidate's verbal answer against the reference answer.\n"
                "Question: {question}\n"
                "Candidate Answer: {user_answer}\n"
                "Reference Answer: {correct_answer}\n\n"
                "Assess:\n"
                "1. Correctness — does the answer address the core concept?\n"
                "2. Keyword coverage — which expected keywords were mentioned or missed?\n"
                "3. Completeness — brief explanation of gaps or strengths in the response"
            ),
            agent=answer_evaluator,
            expected_output="Verbal answer evaluation with correctness, keyword coverage, and actionable feedback",
            output_pydantic=EvaluationResponse,
        )

        self.researcher_crew = Crew(
            agents=[company_researcher, question_preparer],
            tasks=[self._research_task, self._question_task],
            process=Process.sequential,
            memory=False,
        )

        self.evaluator_crew = Crew(
            agents=[answer_evaluator],
            tasks=[self._evaluation_task],
            memory=False,
        )

    async def start(self) -> dict:
        cached = await asyncio.to_thread(
            fetch_questions, self.company, self.role, self.difficulty
        )

        if cached:
            self._questions = cached
            logger.info(
                "Session %s — loaded %d cached questions for %s/%s/%s",
                self.session_id, len(cached), self.company, self.role, self.difficulty,
            )
        else:
            result = await asyncio.to_thread(
                self.researcher_crew.kickoff,
                inputs={
                    "company": self.company,
                    "role": self.role,
                    "difficulty": self.difficulty,
                    "batch_size": str(BATCH_SIZE),
                },
            )
            pool: QuestionPool = result.pydantic
            self._questions = pool.questions

            await asyncio.to_thread(
                store_questions, self.company, self.role, self.difficulty, self._questions
            )
            logger.info(
                "Session %s — generated and stored %d questions for %s/%s/%s",
                self.session_id, len(self._questions), self.company, self.role, self.difficulty,
            )

        self._question_index = 0
        self.current_question = self._questions[0]

        return {
            "session_id": self.session_id,
            "question": self.current_question.model_dump(),
            "question_number": 1,
            "total_questions": len(self._questions),
            "cached": bool(cached),
        }

    async def evaluate(self, user_answer: str) -> dict:
        if self.current_question is None:
            raise ValueError("No active question to evaluate")

        result = await asyncio.to_thread(
            self.evaluator_crew.kickoff,
            inputs={
                "question": self.current_question.question,
                "user_answer": user_answer,
                "correct_answer": self.current_question.answer,
            },
        )

        evaluation = result.pydantic
        self.history.append({
            "question": self.current_question.question,
            "user_answer": user_answer,
            "correct_answer": self.current_question.answer,
            "evaluation": evaluation.model_dump(),
        })
        logger.info("Session %s — answer evaluated (Q #%d)", self.session_id, len(self.history))
        return {
            **evaluation.model_dump(),
            "question_number": self._question_index + 1,
            "total_questions": len(self._questions),
        }

    def next_question(self) -> dict:
        next_idx = self._question_index + 1
        if next_idx >= len(self._questions):
            raise IndexError(
                f"No more questions — answered {len(self._questions)}/{len(self._questions)}. "
                "Call end_interview for your summary."
            )

        self._question_index = next_idx
        self.current_question = self._questions[next_idx]
        return {
            "question": self.current_question.model_dump(),
            "question_number": next_idx + 1,
            "total_questions": len(self._questions),
        }

    def summary(self) -> dict:
        return {
            "session_id": self.session_id,
            "company": self.company,
            "role": self.role,
            "difficulty": self.difficulty,
            "questions_answered": len(self.history),
            "total_questions": len(self._questions),
            "history": self.history,
        }


class InterviewSessionManager:
    def __init__(self) -> None:
        init_db()
        self._sessions: dict[str, InterviewSession] = {}

    def create(self, company: str, role: str, difficulty: str) -> InterviewSession:
        session = InterviewSession(
            session_id=str(uuid4()),
            company=company,
            role=role,
            difficulty=difficulty,
        )
        self._sessions[session.session_id] = session
        return session

    def get(self, session_id: str) -> InterviewSession:
        session = self._sessions.get(session_id)
        if session is None:
            raise KeyError(f"Session '{session_id}' not found")
        return session

    def remove(self, session_id: str) -> InterviewSession:
        session = self._sessions.pop(session_id, None)
        if session is None:
            raise KeyError(f"Session '{session_id}' not found")
        return session

    def list_active(self) -> list[str]:
        return list(self._sessions.keys())
