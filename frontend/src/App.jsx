import { useEffect, useRef, useState } from "react";
import { startSession, chatSession, pauseSession, endSession } from "./services/api";
import useVoice from "./hooks/useVoice";
import { Header, ScenarioBriefing, ResidentProfile } from "./components/Scenario";
import { ConversationTranscript, VoiceControls } from "./components/Simulation";
import FeedbackReport from "./components/Feedback";
import "./App.css";

export default function App() {
  const [session, setSession] = useState(null);
  const [messages, setMessages] = useState([]);
  const [action, setAction] = useState("");
  const [error, setError] = useState("");
  const voice = useVoice();
  const activeRequest = useRef(null);
  const main = useRef(null);
  const screen = !session ? "Briefing" : session.status === "completed" ? "Feedback" : "Simulation";
  const paused = session?.status === "paused";

  useEffect(() => {
    main.current.focus({ preventScroll: true });
    window.scrollTo(0, 0);
  }, [screen]);

  // Pause and end can supersede an in-flight turn. Only the latest request
  // may publish a reply, play audio or unlock the controls.
  async function run(kind, message) {
    const pending = activeRequest.current?.kind;
    const stopping = kind === "pause" || kind === "end";
    if (pending && !(pending === "chat" && stopping)) return;
    if (paused && kind !== "end") return;

    const request = { kind };
    activeRequest.current = request;
    setAction(kind);
    setError("");
    voice.stopListening();
    voice.stopSpeaking();
    if (stopping) setSession({ ...session, status: "paused" });
    if (kind === "chat") {
      setMessages(previous => [...previous, { speaker: "trainee", reply: message }]);
    }

    try {
      const id = session?.session_id;
      const calls = {
        start: startSession,
        chat: () => chatSession(id, message),
        pause: () => pauseSession(id),
        end: () => endSession(id),
      };
      const response = await calls[kind]();
      if (activeRequest.current !== request) return;

      setSession(response);
      if (response.status === "active" && response.speaker === "margaret") {
        setMessages(previous => kind === "start" ? [response] : [...previous, response]);
        voice.speak(response.reply);
      }
    } catch (failure) {
      if (activeRequest.current !== request) return;
      if (session) setSession({ ...session, status: "paused" });
      const recovery = {
        start: "Check the connection and try starting again.",
        chat: "The reply could not be confirmed. End this session before trying again.",
        pause: "Paused locally. The server could not confirm the pause.",
        end: "Try ending the session again to retrieve feedback.",
      };
      setError(failure.message + " " + recovery[kind]);
    } finally {
      if (activeRequest.current === request) {
        activeRequest.current = null;
        setAction("");
      }
    }
  }

  function restart() {
    setSession(null);
    setMessages([]);
    setError("");
  }

  return <>
    <Header screen={screen} />
    <main ref={main} tabIndex={-1}>
      {!session ? (
        <ScenarioBriefing voice={voice} busy={!!action} error={error} start={() => run("start")} />
      ) : screen === "Feedback" ? (
        <FeedbackReport session={session} restart={restart} />
      ) : (
        <section className="simulation">
          <ResidentProfile compact />
          <div className="panel workspace">
            <ConversationTranscript messages={messages} paused={paused} action={action} />
            <VoiceControls {...{ voice, session, paused, action, error, run }} />
          </div>
        </section>
      )}
    </main>
  </>;
}
