from crewai import Crew, Process
from .tasks import create_company_research_task, create_question_task, create_evaluation_task,create_follow_up_question_task,create_follow_up_question_evaluation_task
from .agents import create_company_researcher, create_question_preparer, create_answer_evaluator, create_follow_up_question_generator

def create_researcher_crew() -> Crew:
    return Crew(
            agents=[create_company_researcher(), create_question_preparer()],
            tasks=[create_company_research_task(), create_question_task(create_company_research_task())],
            process=Process.sequential,
            memory=False,
        )
def create_evaluator_crew() -> Crew:
    return Crew(
            agents=[create_answer_evaluator()],
            tasks=[create_evaluation_task()],
            memory=False,
        )

def create_follow_up_question_generator_crew() -> Crew:
    return Crew(
            agents=[create_follow_up_question_generator()],
            tasks=[create_follow_up_question_task()],
            memory=False,
        )
        
def create_follow_up_question_evaluator_crew() -> Crew:
    return Crew(
            agents=[create_answer_evaluator()],
            tasks=[create_follow_up_question_evaluation_task()],
            memory=False,
        )