import { StrictMode, useEffect, useRef, useState } from 'react';
import type { FormEvent } from 'react';
import { createRoot } from 'react-dom/client';
import { ApiError, request } from './api';
import type { Candidate, Conversation, Match, Turn } from './api';
import './style.css';

const example = 'Need in-home respit Sat afternoons only. Spanish if possbl.';
const fieldLabels = { area: 'Service area', age_years: 'Child’s age', window: 'Care window', language: 'Caregiver language' };
const values: Record<string, string> = {
  northbank: 'Northbank', cedar_hill: 'Cedar Hill',
  weekday_evening: 'Weekday evenings', saturday_afternoon: 'Saturday afternoons',
  sunday_afternoon: 'Sunday afternoons', en: 'English', es: 'Spanish',
};

function display(fact: Candidate) {
  if (fact.value === null) return 'Remove preference';
  if (fact.key === 'age_years') return `${fact.value} years old`;
  return values[String(fact.value)] ?? String(fact.value);
}

function FactList({ facts }: { facts: Candidate[] }) {
  return <ul className="facts">
    {facts.map(fact => <li key={fact.key}>
      <div className="fact-row">
        <div><span className="field">{fieldLabels[fact.key]}</span><strong>{display(fact)}</strong></div>
        {fact.strength && <span className="tag">{fact.strength === 'must' ? 'Required' : 'Preferred'}</span>}
      </div>
      <details><summary>Where this came from</summary><blockquote>“{fact.source.quote}”</blockquote></details>
    </li>)}
  </ul>;
}

function MatchCard({ match, needsCheck }: { match: Match; needsCheck: boolean }) {
  return <li className="match-card">
    <h4>{match.name}</h4>
    {match.reasons.length > 0 && <div className="match-notes">
      <strong>What the roster shows</strong>
      <ul>{match.reasons.map(reason => <li key={reason.text}>{reason.text}</li>)}</ul>
    </div>}
    {match.checks.length > 0 && <div className={needsCheck ? 'match-notes check-list' : 'match-notes'}>
      <strong>{needsCheck ? 'Ask the agency' : 'Worth checking'}</strong>
      <ul>{match.checks.map(check => <li key={check.text}>{check.text}</li>)}</ul>
    </div>}
    <details>
      <summary>Roster source</summary>
      <p>{match.source_label} · <time dateTime={match.checked_on}>{match.checked_on}</time></p>
      <small>Record {match.source_id} · Demo roster as of December 18, 2026</small>
    </details>
  </li>;
}

function App() {
  const [conversation, setConversation] = useState<Conversation | null>(null);
  const [turn, setTurn] = useState<Turn | null>(null);
  const [note, setNote] = useState('');
  const [replyTo, setReplyTo] = useState<string | null>(null);
  const [editing, setEditing] = useState(false);
  const [draftNotes, setDraftNotes] = useState<string[]>([]);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const [mode, setMode] = useState('');
  const inFlight = useRef(false);
  const retry = useRef<{ note: string; replyTo: string | null; id: string } | null>(null);
  const focus = useRef<HTMLHeadingElement>(null);
  const textarea = useRef<HTMLTextAreaElement>(null);

  useEffect(() => {
    request<{mode: string}>('health').then(data => setMode(data.mode)).catch(() => {});
  }, []);

  useEffect(() => {
    if (turn && !editing) focus.current?.focus();
  }, [turn, editing]);

  async function newIntake() {
    if (inFlight.current) return;
    inFlight.current = true;
    setBusy(true);
    setError('');
    try {
      const next = await request<Conversation>('conversations', {});
      setConversation(next);
      setTurn(null);
      setReplyTo(null);
      setNote('');
      setEditing(false);
      setDraftNotes([]);
      retry.current = null;
      requestAnimationFrame(() => textarea.current?.focus());
    } catch (failure) {
      setError(failure instanceof Error ? failure.message : 'Could not start a search.');
    } finally {
      inFlight.current = false;
      setBusy(false);
    }
  }

  async function submitNote(text: string) {
    if (inFlight.current || !text.trim()) return;
    inFlight.current = true;
    setBusy(true);
    setError('');
    try {
      const current = conversation ?? await request<Conversation>('conversations', {});
      setConversation(current);
      const reviewNote = text.trim();
      if (retry.current?.note !== reviewNote || retry.current.replyTo !== replyTo) {
        retry.current = {note: reviewNote, replyTo, id: crypto.randomUUID()};
      }
      const submitted = retry.current;
      const nextTurn = await request<Turn>(`conversations/${current.id}/turns`, {
        request_id: submitted.id,
        message: submitted.note,
        ...(replyTo ? { reply_to: replyTo } : {}),
      });
      if (nextTurn.state === 'saved_search') {
        const refreshed = await request<Conversation>(`conversations/${current.id}`);
        setConversation(refreshed);
      }
      setTurn(nextTurn);
      if (nextTurn.state === 'review' || (nextTurn.state === 'clarify' && !nextTurn.notice)) {
        const earlier = replyTo ? draftNotes : [];
        setDraftNotes([...earlier, reviewNote]);
      } else if (nextTurn.state === 'saved_search') {
        setDraftNotes([]);
      }
      if (nextTurn.question) {
        if (!nextTurn.notice) setNote('');
        setReplyTo(nextTurn.id);
      } else {
        setReplyTo(null);
        if (nextTurn.state === 'saved_search') setNote('');
      }
      setEditing(false);
      retry.current = null;
    } catch (failure) {
      setError(failure instanceof Error ? failure.message : 'Could not review this note.');
      if (failure instanceof ApiError && failure.status === 409 && replyTo && draftNotes.length) {
        setError('This question or review is out of date. Choose Edit earlier note to start a new review.');
      }
    } finally {
      inFlight.current = false;
      setBusy(false);
    }
  }

  function submit(event: FormEvent) {
    event.preventDefault();
    void submitNote(note);
  }

  function chooseStrength(answer: string) {
    if (inFlight.current) return;
    setNote(answer);
    void submitNote(answer);
  }

  function editEarlierNote() {
    // Keep the reply visible below the editor if there isn't room to combine it.
    const earlier = draftNotes.join(' ');
    const combined = [earlier, note].filter(Boolean).join(' ');
    setNote(combined.length <= 600 ? combined : earlier.slice(0, 600));
    if (combined.length > 600 && note) setDraftNotes([...draftNotes, note]);
    setReplyTo(null);
    setEditing(true);
    setError('');
    retry.current = null;
    requestAnimationFrame(() => textarea.current?.focus());
  }

  async function confirm() {
    if (!conversation || !turn || inFlight.current) return;
    inFlight.current = true;
    setBusy(true);
    setError('');
    try {
      const next = await request<Conversation>(`conversations/${conversation.id}/turns/${turn.id}/confirm`, {});
      setConversation(next);
      setTurn(next.turns.at(-1) ?? null);
      setDraftNotes([]);
      setNote('');
      setReplyTo(null);
    } catch (failure) {
      setError(failure instanceof Error ? failure.message : 'Could not save these details.');
    } finally {
      inFlight.current = false;
      setBusy(false);
    }
  }

  const reviewing = !editing && turn?.state === 'review' && turn.applied_revision === null;
  const clarifying = !editing && turn?.state === 'clarify';
  const askingStrength = clarifying && turn.question?.key === 'language' && !!turn.question.language;
  const updatingSearch = conversation?.matches.state === 'ready';
  const noteLabel = clarifying
    ? 'Type your answer'
    : updatingSearch
      ? 'What’s changed? You can update the day, time, or language preference.'
      : 'Tell us if you prefer a caregiver who speaks a particular language.';
  const notePlaceholder = clarifying
    ? askingStrength ? 'For example, if possible' : ''
    : updatingSearch ? 'Actually, Sunday afternoons only.' : 'Saturday afternoons only. Spanish if possible.';
  const showMatches = !editing && !reviewing && !clarifying && turn?.state !== 'unsupported'
    && updatingSearch;
  const matchCount = (conversation?.matches.documented.length ?? 0) + (conversation?.matches.verify.length ?? 0);

  return <>
    <header className="top"><div className="frame top-content">
      <img src="/florence-wordmark.webp" width="157" height="43" alt="Florence" />
      <span className="demo">Fictional demo</span>
    </div></header>

    <main className="frame">
      <div className="intro">
        <p className="eyebrow">In-home respite</p>
        <h1>Find a caregiver who fits your child’s routine</h1>
      </div>

      {error && <p className="error box" role="alert">{error}</p>}
      {turn?.state === 'unsupported' && turn.notice && !editing && <section className="box" aria-labelledby="notice-heading">
        <h2 id="notice-heading" ref={focus} tabIndex={-1}>Try a different note</h2>
        <p>{turn.notice}</p>
      </section>}

      {reviewing ? <section className="box" aria-labelledby="review-heading">
        <h2 id="review-heading" ref={focus} tabIndex={-1}>Review your search details</h2>
        <p>Check the changes before saving them and finding matches.</p>
        <FactList facts={turn.proposals} />
        <div className="actions">
          <button className="primary" disabled={busy} onClick={confirm}>{busy ? 'Saving…' : 'Save and see matches'}</button>
          <button className="secondary" disabled={busy} onClick={() => {
            setNote(draftNotes.join(' ').slice(0, 600));
            setEditing(true);
            requestAnimationFrame(() => textarea.current?.focus());
          }}>Edit note</button>
        </div>
      </section> : <form className="box" onSubmit={submit}>
        <h2 ref={!showMatches && turn?.state !== 'unsupported' ? focus : undefined} tabIndex={-1}>
          {clarifying ? turn.question?.text : updatingSearch ? 'Update your search' : 'When do you need care?'}
        </h2>
        {clarifying && turn.notice && <p role="status">{turn.notice}</p>}
        {askingStrength && <div className="actions language-actions">
          <button className="secondary" type="button" disabled={busy} onClick={() => chooseStrength('Required')}>Required</button>
          <button className="secondary" type="button" disabled={busy} onClick={() => chooseStrength('Preferred')}>Preferred</button>
        </div>}
        <label htmlFor="note">{noteLabel}</label>
        <textarea
          id="note" ref={textarea} maxLength={600} required rows={3} value={note}
          placeholder={notePlaceholder}
          onChange={event => setNote(event.target.value)} disabled={busy}
        />
        <div className="actions">
          <button className="primary" type="submit" disabled={busy || !note.trim()}>
            {busy ? 'Working…' : clarifying ? 'Continue' : 'Review details'}
          </button>
          {!clarifying && !note && !updatingSearch && <button className="secondary" type="button" disabled={busy} onClick={() => {
            setNote(example);
            textarea.current?.focus();
          }}>Try an example</button>}
        </div>
        {draftNotes.length > 0 && <details>
          <summary>Earlier note and answers</summary>
          {draftNotes.map((text, index) => <blockquote key={index}>{text}</blockquote>)}
          {!editing && <button className="secondary" type="button" disabled={busy} onClick={editEarlierNote}>Edit earlier note</button>}
        </details>}
      </form>}

      <div className="status" role="status">{busy ? 'Working on your request.' : showMatches ? `${matchCount} caregiver leads.` : ''}</div>

      {showMatches && <section className="results" aria-labelledby="results-heading">
        <h2 id="results-heading" ref={focus} tabIndex={-1}>Caregiver matches</h2>
        <p>Based on your saved search details and the agency’s roster, these caregivers could be a good fit.</p>
        {matchCount === 0 && <p className="box">No caregivers match these requirements. If your plans are flexible, update your search above.</p>}
        {conversation.matches.documented.length > 0 && <section aria-labelledby="documented-heading">
          <h3 id="documented-heading" className="group-label">Documented fits</h3>
          <ul className="card-grid">{conversation.matches.documented.map(match =>
            <MatchCard key={match.provider_id} match={match} needsCheck={false} />
          )}</ul>
        </section>}
        {conversation.matches.verify.length > 0 && <section aria-labelledby="check-heading">
          <h3 id="check-heading" className="group-label">Needs a check</h3>
          <ul className="card-grid">{conversation.matches.verify.map(match =>
            <MatchCard key={match.provider_id} match={match} needsCheck />
          )}</ul>
        </section>}
      </section>}

      {conversation && <section className="box saved">
        <details>
          <summary>Saved search details</summary>
          <FactList facts={conversation.facts} />
        </details>
        <button type="button" className="secondary" disabled={busy} onClick={newIntake}>Start a new search</button>
      </section>}

      {!conversation && <button className="secondary" disabled={busy} onClick={newIntake}>Open saved search details</button>}
      <footer>
        <p>Use only made-up details in this assessment.</p>
        {mode && <p>Input mode · {mode === 'claude' ? 'Claude' : 'Local parser'}</p>}
      </footer>
    </main>
  </>;
}

createRoot(document.getElementById('root')!).render(<StrictMode><App /></StrictMode>);
