from crewai import Agent, LLM
from crewai_tools import SerperDevTool

from ..settings import Settings

settings = Settings()

llm = LLM(
    model="gemini/gemini-2.5-flash",
    api_key=settings.GOOGLE_API_KEY,
)

search_tool = SerperDevTool()

def create_company_researcher() -> Agent:
    return Agent(
    role="Company Research Specialist",
    goal="Gather information about the company and create interview questions and answers",
    backstory=(
        "You are an expert in researching companies and creating technical "
        "interview questions. Questions that test both theoretical knowledge "
        "and technical skills."
    ),
    tools=[search_tool],
    llm=llm,
        memory=False,
    )

def create_question_preparer() -> Agent:
    return Agent(
    role="Question Preparer",
    goal="Prepare a diverse pool of interview questions with answers based on the research provided.",
    backstory=(
        "You are an expert in creating technical interview questions. "
        "You have deep knowledge of tech industry hiring practices and "
        "can create a comprehensive set of questions that cover different "
        "topics, ranging from theoretical knowledge to practical skills. "
        "You ensure no two questions overlap in subject area."
    ),
    llm=llm,
    memory=False,
)
def create_follow_up_question_generator() -> Agent:
    return Agent(
    role="Follow Up Question Generator",
    goal="Generate a follow up question based on the user's answer",
    backstory="""You are an expert technical interviewer who knows how to create
    meaningful follow-up questions that probe deeper into a candidate's knowledge
    and understanding. You can create questions that build upon previous answers
    and test different aspects of the candidate's technical expertise.""",
    llm=llm,
    memory=False,
)
def create_answer_evaluator() -> Agent:
    return Agent(
    role="Answer Evaluator",
    goal="Evaluate if the given answer is correct for the question and give feedback to the user",
    backstory=(
        "You are a senior technical interviewer who evaluates answers "
        "against the expected solution. You know how to identify if an answer "
        "is technically correct and complete."
    ),
    llm=llm,
)

