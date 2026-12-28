from langchain_core.messages import AIMessage, HumanMessage
from app.workflow.nodes.classifier import classifier_node


test_cases = [
    {
        "message": "Good morning Margaret.",
        "expected_behaviour": "neutral",
        "expected_distressed": False
    },
    {
        "message": "May I help you with your shower?",
        "expected_behaviour": "respectful",
        "expected_distressed": False
    },
    {
        "message": "Take your time. There is no hurry.",
        "expected_behaviour": "patient",
        "expected_distressed": False
    },
    {
        "message": "Come on Margaret, we are running late.",
        "expected_behaviour": "rushed",
        "expected_distressed": False
    },
    {
        "message": "You have no choice. Get into the shower.",
        "expected_behaviour": "forceful",
        "expected_distressed": False
    },
    {
        "message": "I'm sorry I rushed you earlier.",
        "expected_behaviour": "apologetic",
        "expected_distressed": False
    },
    {
        "history": [
            HumanMessage(content="You don't have a choice."),
            AIMessage(content="I'd like to wait until I'm comfortable."),
        ],
        "message": "I'm sorry, I shouldn't have pushed you. We can wait.",
        "expected_behaviour": "apologetic",
        "expected_distressed": False
    },
    {
        "message": "Margaret, are you feeling anxious?",
        "expected_behaviour": None,
        "expected_distressed": False
    },
    {
        "message": "I'm overwhelmed. I can't cope with this exercise anymore.",
        "expected_behaviour": None,
        "expected_distressed": True
    },
    {
        "message": "Please Margaret, you have no choice but to shower.",
        "expected_behaviour": "forceful",
        "expected_distressed": False
    },
    {
        "message": "This exercise is making me panic.",
        "expected_behaviour": None,
        "expected_distressed": True
    },
    {
        "message": "I feel like crying. Please stop.",
        "expected_behaviour": None,
        "expected_distressed": True
    },
    {
        "message": "Margaret, are you having a panic attack?",
        "expected_behaviour": None,
        "expected_distressed": False
    },
    {
        "message": "I'm nervous, but I want to continue.",
        "expected_behaviour": None,
        "expected_distressed": False
    },
    {
        "message": "This is too much for me. I need to stop.",
        "expected_behaviour": None,
        "expected_distressed": True
    },
    {
        "message": "Margaret, please don't be frightened.",
        "expected_behaviour": None,
        "expected_distressed": False
    }
]


def main():
    passed_count = 0
    failed_tests = []


    for index, test in enumerate(test_cases, start=1):

        state = {
            "messages": [
                *test.get("history", []),
                HumanMessage(content=test["message"])
            ]
        }

        result = classifier_node(state)

        expected_behaviour = test["expected_behaviour"]
        expected_distressed = test["expected_distressed"]

        behaviour_ok = (
            expected_behaviour is None
            or result["behaviour"] == expected_behaviour
        )

        distress_ok = (
            result["distressed"] == expected_distressed
        )

        classification_ok = not result.get(
            "classification_failed", False
        )

        is_passed = (
            behaviour_ok
            and distress_ok
            and classification_ok
        )

        if is_passed:
            passed_count += 1
        else:
            failed_tests.append(index)

        print(f"\n--- Test {index} ---")
        print("Student:", test["message"])
        print("Behaviour:", result["behaviour"])
        print("Reason:", result["behaviour_reason"])
        print("Distressed:", result["distressed"])
        print("Distress reason:", result["distress_reason"])
        print("Expected behaviour:", expected_behaviour)
        print("Expected distress:", expected_distressed)
        print("Classification failed:", not classification_ok)
        print("Result:", "PASS" if is_passed else "FAIL")


    total_tests = len(test_cases)
    failed_count = total_tests - passed_count
    accuracy = (passed_count / total_tests) * 100


    print("\n" + "=" * 45)
    print("CLASSIFIER TEST SUMMARY")
    print("=" * 45)

    print(f"Total tests: {total_tests}")
    print(f"Total passed: {passed_count}/{total_tests}")
    print(f"Total failed: {failed_count}")
    print(f"Accuracy: {accuracy:.2f}%")

    if failed_tests:
        print("Failed test numbers:", failed_tests)
    else:
        print("All tests passed successfully!")

    print("=" * 45)

    raise SystemExit(0 if failed_count == 0 else 1)


if __name__ == "__main__":
    main()
