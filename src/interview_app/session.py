from __future__ import annotations

import asyncio
import logging
from dataclasses import dataclass, field

from ..db.database import fetch_questions, init_db, store_questions
from ..models import QuestionAnswerPair, QuestionPool
from ..crew_logics.crews import create_researcher_crew, create_evaluator_crew, create_follow_up_question_generator_crew, create_follow_up_question_evaluator_crew
logger = logging.getLogger(__name__)

BATCH_SIZE = 10


@dataclass
class InterviewSession:
    session_id: str
    company: str
    role: str
    difficulty: str
    _questions: list[QuestionAnswerPair] = field(default_factory=list)
    _question_index: int = -1
    current_question: QuestionAnswerPair | None = None
    current_follow_up_question: str | None = None
    history: list[dict] = field(default_factory=list)

    def __post_init__(self) -> None:

        self.researcher_crew = create_researcher_crew()
        self.evaluator_crew = create_evaluator_crew()
        self.follow_up_question_generator_crew = create_follow_up_question_generator_crew()
        self.follow_up_question_evaluator_crew = create_follow_up_question_evaluator_crew()

    async def start(self) -> dict:
        cached = await fetch_questions(self.company, self.role, self.difficulty)

        if cached:
            self._questions = cached
            logger.info(
                "Session %s — loaded %d cached questions for %s/%s/%s",
                self.session_id, len(cached), self.company, self.role, self.difficulty,
            )
        else:
            result = await self.researcher_crew.akickoff(
                inputs={
                    "company": self.company,
                    "role": self.role,
                    "difficulty": self.difficulty,
                    "batch_size": str(BATCH_SIZE),
                },
            )
            pool: QuestionPool = result.pydantic
            self._questions = pool.questions

            await store_questions(self.company, self.role, self.difficulty, self._questions)
            logger.info(
                "Session %s — generated and stored %d questions for %s/%s/%s",
                self.session_id, len(self._questions), self.company, self.role, self.difficulty,
            )

        return {
            "session_id": self.session_id,
            "cached": bool(cached),
        }

    async def evaluate(self, user_answer: str, follow_up_question_user_answer: str) -> dict:
        if self.current_question is None:
            raise ValueError("No active question to evaluate")

        result = await self.evaluator_crew.akickoff(
            inputs={
                "question": self.current_question.question,
                "user_answer": user_answer,
                "follow_up_question": self.current_follow_up_question,
                "follow_up_question_user_answer": follow_up_question_user_answer,
                "correct_answer": self.current_question.answer,
            },
        )

        evaluation = result.pydantic
        self.history.append({
            "question": self.current_question.question,
            "user_answer": user_answer,
            "follow_up_question": self.current_follow_up_question,
            "follow_up_question_user_answer": follow_up_question_user_answer,
            "correct_answer": self.current_question.answer,
            "evaluation": evaluation.model_dump(),
        })
        logger.info("Session %s — answer evaluated (Q #%d)", self.session_id, len(self.history))
        return {
            **evaluation.model_dump(),
            "question_number": self._question_index + 1,
            "total_questions": len(self._questions),
        }

    async def ask_question(self) -> dict:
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



    async def ask_follow_up_question(self,user_answer: str, difficulty: str) -> dict:
        result = await self.follow_up_question_generator_crew.akickoff(
            inputs={
                "question": self.current_question.question,
                "user_answer": user_answer,
                "difficulty": difficulty
            },)
        return result.pydantic.model_dump()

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
        self._sessions: dict[str, InterviewSession] = {}

    async def create(self, session_id: str, company: str, role: str, difficulty: str) -> InterviewSession:
        await init_db()
        session = InterviewSession(
            session_id=session_id,
            company=company,
            role=role,
            difficulty=difficulty,
        )
        self._sessions[session_id] = session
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