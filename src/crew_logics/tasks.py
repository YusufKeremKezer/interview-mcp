from crewai import Task
from ..models import EvaluationResponse,QuestionAnswerPair,QuestionPool
from .agents import (create_answer_evaluator,
create_follow_up_question_generator,
create_question_preparer,
create_company_researcher)
from ..settings import settings


def create_follow_up_question_evaluation_task() -> Task:
    return Task(
            description=(
                "Evaluate the follow up question based on the user's answer.\n"
                "Question: {follow_up_question}\n"
                "User Answer: {follow_up_question_user_answer}"
            ),
            agent=create_answer_evaluator(),
            expected_output="A follow up question evaluation with correctness, keyword coverage, and actionable feedback",
            output_pydantic=EvaluationResponse
            )

def create_follow_up_question_task() -> Task:
    return Task(
            description=(
            """ Create a Follow-up Question and its answer based on the provided context below:
                Company: {company}
                Role: {role}
                Difficulty: {difficulty}
                Main Question : {question}
                User Answer: {user_answer}
            """),
            agent=create_follow_up_question_generator(),
            expected_output="A follow-up interview question and its correct answer",
            output_pydantic=QuestionAnswerPair,
        )
def create_evaluation_task() -> Task:
    return Task(
            description=(
                "Evaluate the candidate's verbal answer against the reference answer.\n"
                "Question: {question}\n"
                "Candidate Answer: {user_answer}\n"
                "Follow-up Question: {follow_up_question}\n"
                "Follow-up Question Candidate Answer: {follow_up_question_user_answer}\n"
                "Correct Answer to main question: {correct_answer}\n\n"
                "Assess:\n"
                "1. Correctness — does the answer address the core concept?\n"
                "2. Keyword coverage — which expected keywords were mentioned or missed?\n"
                "3. Completeness — brief explanation of gaps or strengths in the response"
            ),
            agent=create_answer_evaluator(),
            expected_output="Verbal answer evaluation with correctness, keyword coverage, and actionable feedback",
            output_pydantic=EvaluationResponse,
        )

def create_question_task(research_task: Task) -> Task:
    return Task(
            description=(
                "Using the research, generate exactly {batch_size} voice-friendly interview "
                "questions with reference answers for a {role} at {difficulty} level.\n\n"
                "Requirements:\n"
                "- Questions must be answerable verbally — no coding, diagrams, or whiteboard\n"
                "- Each question covers a DIFFERENT topic\n"
            ),
            agent=create_question_preparer(),
            expected_output=f"A pool of {settings.BATCH_SIZE} voice-friendly interview questions with keyword-annotated reference answers",
            output_pydantic=QuestionPool,
            context=[research_task],
        )

def create_company_research_task() -> Task:
    return Task(
            description=(
                "Research {company}'s technical hiring for {role} at {difficulty} level, "
                "focused on voice-only interview format.\n"
                "that require no coding or whiteboard.\n"
            ),
            agent=create_company_researcher(),
            expected_output=(
                "A structured knowledge base containing verbal-friendly technical questions"
            ),
        )