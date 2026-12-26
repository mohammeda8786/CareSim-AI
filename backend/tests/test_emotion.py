from app.workflow.nodes.emotion import emotion_node
from app.workflow.nodes.distress import distress_node
from app.workflow.nodes.failure import failure_node


def main():
    state = {
        "trust": 40,
        "anxiety": 30,
        "status": "active"
    }


    behaviours = [
        "respectful",
        "patient",
        "forceful",
        "forceful",
        "apologetic",
        "neutral"
    ]


    print("INITIAL EMOTIONAL STATE")
    print("Trust:", state["trust"])
    print("Anxiety:", state["anxiety"])


    for index, behaviour in enumerate(behaviours, start=1):

        state["behaviour"] = behaviour

        result = emotion_node(state)

        state.update(result)

        print(f"\n--- Turn {index} ---")
        print("Behaviour:", behaviour)
        print("Trust:", state["trust"])
        print("Anxiety:", state["anxiety"])

        assert 0 <= state["trust"] <= 100
        assert 0 <= state["anxiety"] <= 100


    assert state["trust"] == 25
    assert state["anxiety"] == 60


    print("\n--- Boundary Test ---")

    boundary_result = emotion_node({
        "trust": 5,
        "anxiety": 95,
        "behaviour": "forceful"
    })

    assert boundary_result["trust"] == 0
    assert boundary_result["anxiety"] == 100

    print("Boundary test: PASS")


    print("\n--- Distress Handler Test ---")

    distress_result = distress_node(state)

    assert distress_result["status"] == "paused"

    print("Status:", distress_result["status"])
    print("Response:", distress_result["reply"])


    print("\n--- Technical Failure Test ---")

    failure_result = failure_node(state)

    assert failure_result["status"] == "paused"

    print("Status:", failure_result["status"])
    print("Response:", failure_result["reply"])


    print("\nAll tests passed successfully!")


if __name__ == "__main__":
    main()
