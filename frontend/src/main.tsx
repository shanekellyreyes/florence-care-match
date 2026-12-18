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
      setBusy(false);
    }
  }

  async function submit(event: FormEvent) {
    event.preventDefault();
    if (busy || !note.trim()) return;
    setBusy(true);
    setError('');
    try {
      const current = conversation ?? await request<Conversation>('conversations', {});
      setConversation(current);
      const reviewNote = note.trim();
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
      setDraftNotes(nextTurn.state === 'review' || nextTurn.state === 'clarify'
        ? [...(replyTo ? draftNotes : []), reviewNote]
        : []);
      if (nextTurn.question) {
        setNote('');
        setReplyTo(nextTurn.id);
      } else {
        setReplyTo(null);
        if (nextTurn.state !== 'review') setNote('');
      }
      setEditing(false);
      retry.current = null;
    } catch (failure) {
      setError(failure instanceof Error ? failure.message : 'Could not review this note.');
      if (failure instanceof ApiError && failure.status === 409) setReplyTo(null);
    } finally {
      setBusy(false);
    }
  }

  async function confirm() {
    if (!conversation || !turn || busy) return;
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
      setBusy(false);
    }
  }

  const reviewing = !editing && turn?.state === 'review' && turn.applied_revision === null;
  const clarifying = !editing && turn?.state === 'clarify';
  const updatingSearch = conversation?.matches.state === 'ready';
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
        <h1>Find a caregiver match</h1>
        <p>Dana has finished intake with her respite agency. She can now see who on its roster might fit her family’s routine.</p>
      </div>

      {error && <p className="error box" role="alert">{error}</p>}
      {turn?.notice && !editing && <section className="box" aria-labelledby="notice-heading">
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
          {clarifying ? 'One quick question' : updatingSearch ? 'Update your search' : 'When do you need care?'}
        </h2>
        <label htmlFor="note">{clarifying ? turn.question?.text : updatingSearch ? 'What’s changed? You can update the day, time, or language preference.' : 'Describe what would work for your family.'}</label>
        <textarea
          id="note" ref={textarea} maxLength={600} required rows={3} value={note}
          placeholder={clarifying ? '' : updatingSearch ? 'Actually, Sunday afternoons only.' : 'Saturday afternoons only. Spanish if possible.'}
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
