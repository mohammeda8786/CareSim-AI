
const BASE_URL =
  import.meta.env?.VITE_API_URL ||
  "http://127.0.0.1:8000/api/v1";

// Share only identical pending submissions. Pause and end stay independent.
const pending = new Map();

function request(endpoint, body) {
  const key = JSON.stringify([endpoint, body]);
  if (pending.has(key)) return pending.get(key);
  const response = post(endpoint, body).finally(() => pending.delete(key));
  pending.set(key, response);
  return response;
}

async function post(endpoint, body) {
  const controller = new AbortController();
  const timeout = setTimeout(() => controller.abort(), endpoint === "start" ? 15000 : 300000);
  let response;
  let data;
  try {
    response = await fetch(`${BASE_URL}/session/${endpoint}`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify(body || {}),
      signal: controller.signal,
    });
    data = await response.json();
  } catch {
    throw new Error("Could not reach the simulation service.");
  } finally {
    clearTimeout(timeout);
  }

  if (!response.ok) {
    if (response.status === 404 && endpoint !== "start") {
      throw new Error("The server no longer has this session. Reload to start a new one.");
    }
    throw new Error("The simulation service could not complete the request.");
  }

  return data;
}

export const startSession = () =>
  request("start");

export const chatSession = (sessionId, message) =>
  request("chat", {
    session_id: sessionId,
    message,
  });

export const pauseSession = (sessionId) =>
  request("pause", {
    session_id: sessionId,
  });

export const endSession = (sessionId) =>
  request("end", {
    session_id: sessionId,
  });
