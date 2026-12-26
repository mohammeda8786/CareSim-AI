import { useRef } from "react";
import { HeartPulse, CircleHelp, Check, X, House, Brain, UserRound, ArrowRight,
  Mic, Volume2, ShieldCheck, Lightbulb } from "lucide-react";
import portrait from "../assets/margaret.png";
import { objectives } from "./objectives";
import { LoadingState, ErrorState } from "./States";

export function Header({ screen }) {
  const help = useRef(null);
  const steps = ["Briefing", "Simulation", "Feedback"];
  return <>
    <header>
      <div className="bar">
        <div className="brand"><span><HeartPulse size={26} /></span>CareSim AI</div>
        <p>Practice with empathy. Care with confidence.</p>
        <button className="help" onClick={() => help.current.showModal()}>
          <CircleHelp />How it works
        </button>
      </div>
      <dialog ref={help} aria-labelledby="guide">
        <button className="close" aria-label="Close guide" onClick={() => help.current.close()}><X /></button>
        <h2 id="guide">How it works</h2>
        <p>Start the simulation and listen to Margaret or read her words. Use fictional information only.</p>
        <p>Select Speak and allow microphone access. Choose Finish, check your words and press Send. You can also type at any time between turns.</p>
        <p>Pause stops the conversation permanently. End session requests feedback on the conversation so far.</p>
      </dialog>
    </header>
    <ol aria-label="Session progress" className="steps">
      {steps.map((step, i) => {
        const done = i < steps.indexOf(screen);
        return <li key={step} aria-current={screen === step ? "step" : undefined}>
          <span>{done ? <Check aria-label="Completed" /> : i + 1}</span>{step}
        </li>;
      })}
    </ol>
  </>;
}

export function ResidentProfile({ compact }) {
  return <aside className={compact ? "profile panel compact" : "profile panel"}>
    <img src={portrait} alt="Margaret, a fictional resident" />
    <div className="bio">
      <h2>Margaret</h2>
      <p><UserRound />82 years old</p>
      <p><House />Residential care</p>
      <p><Brain />Mild memory difficulties</p>
    </div>
  </aside>;
}

export function ScenarioBriefing({ voice, busy, error, start }) {
  return <>
    <section className="briefing">
      <ResidentProfile />
      <div className="intro">
        <p className="scenario"><strong>Scenario 01</strong> — Personal Care and Consent</p>
        <h1>Meet Margaret</h1>
        <p>Margaret is reluctant to shower today. As her caregiver, explore her concerns and ask how you can help.</p>
        <h2>Learning objectives</h2>
        {objectives.map(({ title, Icon, goal }) =>
          <div className="goal" key={title}>
            <span className="icon"><Icon /></span>
            <div><h3>{title}</h3><p>{goal}</p></div>
          </div>
        )}
        <p className="hint"><Lightbulb />Success means respecting Margaret’s choice. You don’t need to convince her to shower.</p>
        <div className="devices">
          <span><Mic />{voice.supported ? "Allow mic access when prompted" : "Mic unavailable · Type instead"}</span>
          <span><Volume2 />{voice.playback ? "Turn on your speakers" : "Read replies on screen"}</span>
        </div>
        <ErrorState message={error} />
        <button className="primary start" onClick={start} disabled={busy}>
          {busy ? <LoadingState>Starting…</LoadingState> : <>Start Simulation <ArrowRight /></>}
        </button>
      </div>
    </section>
    <p className="privacy"><ShieldCheck />Use fictional information only. Browser speech recognition may use online services.</p>
  </>;
}
