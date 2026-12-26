from fastapi.testclient import TestClient
from app.main import app
from app.config import settings
import time


BASE_URL = "/api/v1"


def main():
    with TestClient(app) as client:

        print("\n--- HEALTH CHECK ---")

        response = client.get(
            f"{BASE_URL}/health"
        )

        assert response.status_code == 200

        assert response.json()["llm_provider"] == settings.LLM_PROVIDER
        assert response.json()["model"] == getattr(settings, settings.LLM_PROVIDER.upper() + "_MODEL")


        print("\n--- START SESSION ---")

        response = client.post(
            f"{BASE_URL}/session/start"
        )

        assert response.status_code == 201

        data = response.json()

        session_id = data["session_id"]

        print(data)

        assert data["status"] == "active"


        print("\n--- CHAT TEST ---")

        start_time = time.perf_counter()

        response = client.post(
            f"{BASE_URL}/session/chat",
            json={
                "session_id": session_id,
                "message": (
                    "Good morning Margaret. "
                    "Would you like a warm towel?"
                )
            }
        )

        elapsed = time.perf_counter() - start_time

        assert response.status_code == 200

        data = response.json()

        print(data)

        print(f"Response time: {elapsed:.2f} seconds")

        assert data["status"] == "active"
        assert data["speaker"] == "margaret"
        assert data["turn_count"] == 1


        print("\n--- DISTRESS TEST ---")

        response = client.post(
            f"{BASE_URL}/session/chat",
            json={
                "session_id": session_id,
                "message": (
                    "I'm overwhelmed. "
                    "I can't continue this exercise."
                )
            }
        )

        assert response.status_code == 200

        data = response.json()

        print(data)

        assert data["distressed"] is True
        assert data["status"] == "paused"
        assert data["speaker"] == "system"


        print("\n--- BLOCK PAUSED SESSION ---")

        response = client.post(
            f"{BASE_URL}/session/chat",
            json={
                "session_id": session_id,
                "message": "Hello Margaret"
            }
        )

        assert response.status_code == 409

        print("Paused session correctly blocked.")


        print("\n--- END SESSION AND FEEDBACK ---")

        response = client.post(
            f"{BASE_URL}/session/end",
            json={
                "session_id": session_id
            }
        )

        assert response.status_code == 200

        data = response.json()

        print(data)

        assert data["status"] == "completed"
        assert data["feedback_available"] is True

        assert "communication" in data["feedback"]
        assert "consent" in data["feedback"]
        assert "dignity" in data["feedback"]


        print("\n--- CACHED FEEDBACK TEST ---")

        response = client.post(
            f"{BASE_URL}/session/end",
            json={"session_id": session_id}
        )

        assert response.status_code == 200
        assert response.json() == data

        print("Cached feedback returned correctly.")


        print("\n--- BLOCK COMPLETED SESSION ---")

        response = client.post(
            f"{BASE_URL}/session/chat",
            json={
                "session_id": session_id,
                "message": "Hello again"
            }
        )

        assert response.status_code == 409

        print("Completed session correctly blocked.")


        print("\n--- MANUAL PAUSE TEST ---")

        response = client.post(
            f"{BASE_URL}/session/start"
        )

        assert response.status_code == 201

        second_session_id = response.json()["session_id"]

        assert second_session_id != session_id

        response = client.post(
            f"{BASE_URL}/session/pause",
            json={
                "session_id": second_session_id
            }
        )

        assert response.status_code == 200
        assert response.json()["status"] == "paused"

        print("Manual pause successful.")


        print("\n--- INVALID SESSION TEST ---")

        response = client.post(
            f"{BASE_URL}/session/chat",
            json={
                "session_id": (
                    "00000000-0000-0000-0000-000000000000"
                ),
                "message": "Hello"
            }
        )

        assert response.status_code == 404

        print("Invalid session correctly rejected.")


        print("\n" + "=" * 45)
        print("ALL API TESTS PASSED SUCCESSFULLY")
        print("=" * 45)


if __name__ == "__main__":
    main()
