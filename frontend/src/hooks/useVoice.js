import { useState, useRef, useEffect } from "react";

const Recognition = window.SpeechRecognition || window.webkitSpeechRecognition;
const synthesis = window.speechSynthesis;
const playback = Boolean(synthesis && window.SpeechSynthesisUtterance);

export default function useVoice() {
  const [listening, setListening] = useState(false);
  const [speaking, setSpeaking] = useState(false);
  const [voiceError, setVoiceError] = useState("");
  const [transcript, setTranscript] = useState("");
  const recorder = useRef(null);
  const speech = useRef(null);

  function stopListening() {
    const current = recorder.current;
    recorder.current = null;
    current?.abort();
    setListening(false);
    setTranscript("");
    setVoiceError("");
  }

  function finishListening() {
    recorder.current?.stop();
  }

  function stopSpeaking() {
    speech.current = null;
    synthesis?.cancel();
    setSpeaking(false);
  }

  function startListening(onDraft) {
    if (!Recognition || recorder.current || speech.current) return;
    setVoiceError("");
    try {
      const recognition = new Recognition();
      recognition.lang = "en-IN";
      recognition.continuous = true;
      recognition.interimResults = true;
      let captured = "";

      recognition.onresult = event => {
        if (recorder.current !== recognition) return;
        // Each event includes earlier segments. Keep interim words for review
        // if the browser ends the recording before finalising them.
        captured = Array.from(event.results, result => result[0].transcript.trim()).join(" ").trim();
        setTranscript(captured);
      };

      function complete(error) {
        if (recorder.current !== recognition) return;
        recorder.current = null;
        setListening(false);
        setTranscript("");
        if (captured) onDraft(captured);
        if (error || !captured) setVoiceError(error || "No speech recognised. Try again or type below.");
      }

      recognition.onend = () => complete();
      recognition.onerror = ({ error }) => {
        const denied = ["not-allowed", "service-not-allowed"].includes(error);
        complete(denied ? "Allow microphone access in browser settings or type below."
          : "Recording stopped. Check your microphone and connection, or type below.");
      };

      recorder.current = recognition;
      setListening(true);
      recognition.start();
    } catch {
      stopListening();
      setVoiceError("Unable to start the microphone. Check permissions or type below.");
    }
  }

  function speak(text) {
    if (!playback || !text) return;
    stopListening();
    stopSpeaking();
    function unavailable() {
      stopSpeaking();
      setVoiceError("Audio unavailable. Read Margaret’s reply in the transcript.");
    }
    try {
      const utterance = new SpeechSynthesisUtterance(text);
      const preferred = synthesis.getVoices().find(voice =>
        voice.lang === "en-GB" && /female|susan|sonia|hazel/i.test(voice.name));
      if (preferred) utterance.voice = preferred;
      utterance.lang = "en-GB";
      utterance.rate = 0.85;
      utterance.pitch = 0.9;
      speech.current = utterance;
      setSpeaking(true);
      utterance.onend = () => {
        if (speech.current !== utterance) return;
        speech.current = null;
        setSpeaking(false);
      };
      utterance.onerror = () => {
        if (speech.current === utterance) unavailable();
      };
      synthesis.speak(utterance);
    } catch {
      unavailable();
    }
  }

  useEffect(() => () => {
    const current = recorder.current;
    recorder.current = null;
    speech.current = null;
    current?.abort();
    synthesis?.cancel();
  }, []);

  return {
    supported: Boolean(Recognition), playback, listening, speaking, voiceError, transcript,
    startListening, stopListening, finishListening, speak, stopSpeaking,
  };
}
