import { CircleCheck, RotateCcw, Sprout, ListChecks } from "lucide-react";
import { objectives } from "./objectives";

export default function FeedbackReport({ session, restart }) {
  const report = session.feedback;
  return <section className="report">
    <h1>Session completed</h1>
    {session.feedback_available && report ? <>
      <div className="cards">
        {objectives.map(({ title, Icon }) =>
          <article className="panel" key={title}>
            <span className="icon"><Icon /></span>
            <h2>{title}</h2>
            <p>{report[title.toLowerCase()]}</p>
          </article>
        )}
      </div>
      <div className="cards">
        {[
          ["Strengths demonstrated", CircleCheck, report.strengths],
          ["Areas for improvement", Sprout, report.improvements],
        ].map(([heading, Icon, items]) =>
          <article className="panel" key={heading}>
            <h2><Icon />{heading}</h2>
            {items?.length ? <ul>{items.map((item, i) => <li key={i}>{item}</li>)}</ul> : <p>None listed.</p>}
          </article>
        )}
      </div>
      <article className="panel summary">
        <h2><ListChecks />Overall feedback</h2>
        <p>{report.overall_feedback}</p>
        <p>For your next practice, choose one moment to discuss with your trainer.</p>
      </article>
    </> : <article className="panel">
      <h2>Feedback unavailable</h2>
      <p>{report?.overall_feedback || "Please review this session with your trainer."}</p>
    </article>}
    <p>This feedback is formative AI-generated guidance. It is not a validated clinical competency assessment.</p>
    <button className="primary" onClick={restart}><RotateCcw />Start New Session</button>
  </section>;
}
