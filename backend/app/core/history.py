import json

from langchain_core.messages import HumanMessage


def transcript(messages):
    pairs = [
        ("trainee" if isinstance(m, HumanMessage) else "margaret", m.text)
        for m in messages
    ]
    return json.dumps(pairs, ensure_ascii=False, separators=(",", ":"))


def resident_history(messages):
    # Keep recent roles native. Pack older turns without summarizing or
    # modifying LangGraph checkpoints. End the archive on a trainee turn.
    if len(messages) <= 12:
        return messages
    archive = HumanMessage(content="Earlier transcript: " + transcript(messages[:-8]))
    return [archive, *messages[-8:]]
