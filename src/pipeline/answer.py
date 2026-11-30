# AI-assisted code: see ai_use/AI_ASSISTANCE.md and the AI-use appendix (ai_use/AI_USE_APPENDIX.md).
"""Hybrid RAG: the six steps of the system for one question.

  1. question            2. local search (laptop)       3. privacy mode (laptop)
  4. cloud answers       5. restore details (laptop)    6. traffic logged (inside ask_cloud)
"""
from src.cloud.client import ask_cloud

ANSWER_SYSTEM = ("You answer questions about the user's personal documents. The context below is the only "
                 "copy of those documents you have, so answer from it alone; anything else would be a guess. "
                 "Reply with a short, direct answer. Copy any placeholder (such as <PERSON_1>) or "
                 "identifier exactly as written. If the answer is not in the context, reply 'Not found'.")


def build_prompt(context, question):
    return f"Context:\n{context}\n\nQuestion: {question}"


def answer_question(store, mode, person_id, question, session):
    passages = store.search(person_id, question)                      # step 2
    context, restore_info = mode.prepare(passages, question)          # step 3
    cloud_answer = ask_cloud(ANSWER_SYSTEM, build_prompt(context, question),
                             {**session, "purpose": "answer"})        # steps 4 + 6
    return {"passages": passages, "sent_context": context, "restore_info": restore_info,   # restore_info stays local
            "cloud_answer": cloud_answer, "answer": mode.restore(cloud_answer, restore_info)}  # step 5
