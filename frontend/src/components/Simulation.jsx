import { useEffect, useRef, useState } from "react";
import { Mic, Square, Pause, VolumeX, Send, Timer, HeartHandshake, X } from "lucide-react";
import { LoadingState, ErrorState } from "./States";

function Duration({ paused }) {
  const [seconds, setSeconds] = useState(0);
  useEffect(() => {
    if (paused) return;
    const start = Date.now();
    const timer = setInterval(() => setSeconds(Math.floor((Date.now() - start) / 1000)), 1000);
    return () => clearInterval(timer);
  }, [paused]);
  const format = n => String(n).padStart(2, "0");
  return <span role="timer" aria-label="Session duration"><Timer />
    {format(Math.floor(seconds / 60))}:{format(seconds % 60)}</span>;
}

export function ConversationTranscript({ messages, paused, action }) {
  const log = useRef(null);
  useEffect(() => {
    log.current.scrollTop = log.current.scrollHeight;
  }, [messages, action]);
  return <>
    <div className="chat-title">
      <h1>Conversation</h1>
      <span className="badge">{paused ? "Paused" : "Live"}</span>
      <Duration paused={paused} />
    </div>
    <div className="log" role="log" aria-label="Conversation transcript" ref={log} tabIndex={0}>
      {messages.map(({ speaker, reply }, index) =>
        <div className={speaker} key={index}>
          <strong>{speaker === "trainee" ? "You" : "Margaret"}</strong>
          <p>{reply}</p>
        </div>
      )}
      {action === "chat" && <LoadingState>Processing your message…</LoadingState>}
    </div>
  </>;
}

function SafetyNotice({ session }) {
  return <section className="safety" role="alert">
    <h2><HeartHandshake />CareSim AI · {session.distressed ? "Take a moment" : "Session paused"}</h2>
    <p>{session.speaker === "system" ? session.reply : "The conversation has stopped. Speak with your trainer if you need support."}</p>
    <p>End the session when you’re ready to see available feedback.</p>
  </section>;
}

function VoiceStatusIndicator({ voice, review }) {
  const label = voice.listening ? "Listening" : voice.speaking ? "Margaret speaking"
    : review ? "Review your words before sending" : voice.supported ? "Ready to listen" : "Voice input unavailable. Type below.";
  return <span role="status">
    {(voice.listening || voice.speaking) && <span className="activity" aria-hidden="true"><i /><i /><i /></span>}
    {label}
  </span>;
}

export function VoiceControls({ voice, paused, session, action, error, run }) {
  const [draft, setDraft] = useState("");
  const [review, setReview] = useState(false);
  const field = useRef(null);
  const busy = !!action;
  const locked = action === "end" || action === "pause";
  const tooLong = draft.trim().length > 1500;

  useEffect(() => {
    if (voice.listening && field.current) field.current.scrollTop = field.current.scrollHeight;
  }, [voice.listening, voice.transcript]);

  function record() {
    if (voice.listening) return voice.finishListening();
    voice.startListening(text => {
      setDraft(previous => [previous.trim(), text].filter(Boolean).join(" "));
      setReview(true);
      requestAnimationFrame(() => field.current?.focus());
    });
  }

  function send(event) {
    event.preventDefault();
    if (!draft.trim() || busy || paused || voice.listening || tooLong) return;
    run("chat", draft.trim());
    setDraft("");
    setReview(false);
  }

  return <div className="controls">
    <ErrorState message={error} />
    {paused ? <SafetyNotice session={session} /> : <>
      <ErrorState message={tooLong ? "Shorten your message to 1,500 characters." : voice.voiceError} />
      <div className="voice">
        {voice.supported && <button className="primary" disabled={busy || voice.speaking} onClick={record}>
          {voice.listening ? <><Square /> Finish</> : <><Mic /> Speak</>}
        </button>}
        {!busy && <VoiceStatusIndicator voice={voice} review={review} />}
        {voice.listening && <button aria-label="Cancel recording" onClick={voice.stopListening}><X />Cancel</button>}
        {voice.speaking && <button onClick={voice.stopSpeaking}><VolumeX />Stop audio</button>}
      </div>
      <form onSubmit={send}>
        <textarea ref={field} rows="2" aria-label="Your message" readOnly={voice.listening}
          placeholder={voice.listening ? "Speak now…" : "Type your message…"}
          value={voice.listening ? voice.transcript : draft}
          onKeyDown={event => {
            if (event.key === "Enter" && !event.shiftKey && !event.nativeEvent.isComposing) send(event);
          }}
          onChange={event => setDraft(event.target.value)} />
        <button className="primary" aria-label="Send message"
          disabled={!draft.trim() || busy || voice.listening || tooLong}><Send /></button>
      </form>
    </>}
    <div className="actions">
      {!paused && <button title="Pausing permanently stops the conversation" onClick={() => run("pause")}><Pause />Pause session</button>}
      {locked && <LoadingState>{action === "end" ? "Preparing feedback…" : "Confirming pause…"}</LoadingState>}
      <button className="end" disabled={locked} onClick={() => run("end")}><Square />End session</button>
    </div>
  </div>;
}
