import sys, os

sys.path.insert( 0, os.path.dirname( os.path.dirname( os.path.abspath( __file__ ) ) ) )

from deepeval.evaluate import evaluate
from deepeval.metrics import TurnRelevancyMetric, KnowledgeRetentionMetric, ConversationCompletenessMetric
from deepeval.test_case import ConversationalTestCase, Turn
from llm import judge_model
from agents.chatbot import chat

judge = judge_model("gpt-6-luna", temperature=0)


user_questions = [
        "Hi! I placed an order last week, the order ID is ORD-1042.",
        "Is it going to arrive on time?",
        "What was the ETA you just mentioned?",   # tests memory retention
        "Can I upgrade to express shipping?",
]
turns = []
history = []
for question in user_questions:
       reply,history, _ = chat(question, history)
       turns.append(Turn(role="user",content=question))
       turns.append(Turn(role="assistant",content=reply))

turnRelevancyMetric = TurnRelevancyMetric(threshold=0.5, model=judge)
knowledgeretentionMetric = KnowledgeRetentionMetric(threshold=0.5, model=judge)
completnessMetric = ConversationCompletenessMetric(threshold=0.5, model=judge)

test_case = ConversationalTestCase(
    turns = turns
)

evaluate(test_cases = [test_case], metrics = [turnRelevancyMetric, knowledgeretentionMetric, completnessMetric])