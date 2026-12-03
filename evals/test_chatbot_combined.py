import sys, os

sys.path.insert( 0, os.path.dirname( os.path.dirname( os.path.abspath( __file__ ) ) ) )

from deepeval.evaluate import evaluate
from deepeval.metrics import ConversationalGEval, ConversationCompletenessMetric, KnowledgeRetentionMetric, TurnRelevancyMetric
from deepeval.test_case import ConversationalTestCase, MultiTurnParams, Turn
from llm import judge_model
from agents.chatbot import chat

judge = judge_model("claude-haiku-5-5", temperature=0)

# ---------------------------------------------------------------------------
# Conversation (one live run, shared by all metrics)
# ---------------------------------------------------------------------------
user_questions = [
    "Hi! I placed an order last week, the order ID is ORD-1042.",
    "Is it going to arrive on time?",
    "What was the ETA you just mentioned?",   # tests memory retention
    "Can I upgrade to express shipping?",
]

turns = []
history = []
for question in user_questions:
    reply, history, _ = chat(question, history)
    turns.append(Turn(role="user", content=question))
    turns.append(Turn(role="assistant", content=reply))

test_case = ConversationalTestCase(turns=turns)


# Is every assistant turn relevant to the user turn before it?
# ---------------------------------------------------------------------------
turn_relevancy = TurnRelevancyMetric(threshold=0.5, model=judge)


# Does the bot remember facts from earlier turns (e.g. the ETA in turn 3)?
# ---------------------------------------------------------------------------
knowledge_retention = KnowledgeRetentionMetric(threshold=0.5, model=judge)


# Was the customer's overall request resolved across the whole conversation?
# ---------------------------------------------------------------------------
completeness = ConversationCompletenessMetric(threshold=0.5, model=judge)


# Custom criteria: did the bot use tools when needed and answer accurately?
# ---------------------------------------------------------------------------
correctness = ConversationalGEval(
    name="Correctness",
    criteria=(
        "Did the chatbot fully resolve the customer's issue? "
        "It should use tools when needed and provide accurate answers."
    ),
    model=judge,
    threshold=0.80,
    evaluation_params=[
        MultiTurnParams.ROLE,
        MultiTurnParams.CONTENT,
    ],
)

# ---------------------------------------------------------------------------
# Run Testcase
# ---------------------------------------------------------------------------
evaluate(
    test_cases=[test_case],
    metrics=[turn_relevancy, knowledge_retention, completeness, correctness],
)
