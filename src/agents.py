from crewai import Agent, LLM
from crewai_tools import SerperDevTool

from settings import Settings

settings = Settings()

llm = LLM(
    model="gemini/gemini-2.5-flash",
    api_key=settings.GOOGLE_API_KEY,
)

search_tool = SerperDevTool()

company_researcher = Agent(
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

question_preparer = Agent(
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

answer_evaluator = Agent(
    role="Answer Evaluator",
    goal="Evaluate if the given answer is correct for the question and give feedback to the user",
    backstory=(
        "You are a senior technical interviewer who evaluates answers "
        "against the expected solution. You know how to identify if an answer "
        "is technically correct and complete."
    ),
    llm=llm,
)

