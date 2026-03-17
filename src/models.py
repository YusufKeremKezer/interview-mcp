from pydantic import BaseModel, Field


class QuestionAnswerPair(BaseModel):
    question: str = Field(description="The interview question")
    answer: str = Field(description="The correct/expected answer")


class QuestionPool(BaseModel):
    questions: list[QuestionAnswerPair] = Field(
        description="A pool of interview questions with their correct answers"
    )


class EvaluationResponse(BaseModel):
    is_correct: bool = Field(description="Whether the answer is correct")
    key_points: str = Field(description="Key points that were correct or missing")
    explanation: str = Field(description="Explanation of why the answer is correct or incorrect")
