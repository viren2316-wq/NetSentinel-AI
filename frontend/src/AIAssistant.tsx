import { useEffect, useRef, useState } from 'react'
import type { FormEvent } from 'react'

import './AIAssistant.css'
import { VoiceInput, SpeakButton } from './VoiceControls'

type AssistantResponse = {
  model: string
  mode: string
  question: string
  answer: string
  recommendation_source: string
  evidence: unknown
}


function getIncidentContext(evidence: unknown): number | null {

  if (
    typeof evidence !== 'object' ||
    evidence === null ||
    !('incident' in evidence)
  ) {
    return null
  }

  const incident = evidence.incident

  if (
    typeof incident !== 'object' ||
    incident === null ||
    !('incident_id' in incident)
  ) {
    return null
  }

  return typeof incident.incident_id === 'number'
    ? incident.incident_id
    : null
}

export default function AIAssistant() {
  const [question, setQuestion] = useState('')
  const [history, setHistory] = useState<AssistantResponse[]>([])
  const [pending, setPending] = useState('')
  const [busy, setBusy] = useState(false)
  const [voiceWorking, setVoiceWorking] = useState(false)
  const [error, setError] = useState('')

  const chatRef = useRef<HTMLDivElement>(null)
  const inputRef = useRef<HTMLInputElement>(null)
  const activeRef = useRef(false)

  useEffect(() => {
    if (chatRef.current) {
      chatRef.current.scrollTop = chatRef.current.scrollHeight
    }
  }, [history, pending])


  useEffect(() => {

    function handleInvestigation(event: Event) {

      const detail = (event as CustomEvent).detail

      if (busy || voiceWorking) {
        setError('Please finish the current investigation first.')
        return
      }

      if (Number.isInteger(detail?.incidentId)) {

        setQuestion(
          `Investigate incident ${detail.incidentId}.`
        )

        inputRef.current?.focus()
      }
    }

    window.addEventListener(
      'netsentinel:investigate',
      handleInvestigation
    )

    return () => window.removeEventListener(
      'netsentinel:investigate',
      handleInvestigation
    )

  }, [busy, voiceWorking])

  async function ask(prompt: string, latest = false) {
    let text = prompt.trim()

    if (activeRef.current || voiceWorking || (!text && !latest)) return

    activeRef.current = true

    setBusy(true)
    setError('')
    setPending(latest ? 'Finding the latest incident...' : text)

    try {
      if (latest) {
        const incidentResponse = await fetch(
          '/api/security/incidents?limit=1'
        )

        if (!incidentResponse.ok) {
          throw new Error('Unable to retrieve latest incident')
        }

        const incidents = await incidentResponse.json()

        if (!incidents.length) {
          throw new Error('No security incidents recorded')
        }

        text = `Investigate incident ${incidents[0].incident_id}. ` +
          'What happened, was it blocked, and what should I do next?'

        setPending(text)
      }

      const response = await fetch('/api/assistant/chat', {
        method: 'POST',

        headers: {
          'Content-Type': 'application/json'
        },

        body: JSON.stringify({
          question: text,
          incident_context: getIncidentContext(
            history[history.length - 1]?.evidence
          )
        })
      })

      const result = await response.json()

      if (!response.ok) {
        throw new Error(
          typeof result.detail === 'string'
            ? result.detail
            : 'Assistant request failed'
        )
      }

      setHistory(previous => [...previous, result])
      setQuestion('')
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : 'Assistant unavailable'
      )
    } finally {
      setPending('')
      setBusy(false)
      activeRef.current = false
    }
  }

  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    ask(question)
  }

  return (
    <section className="ai-section" id="ai-assistant">

      <header className="ai-header">
        <div>
          <h2>NetSentinel AI Assistant</h2>
          <p>Network and security intelligence</p>
        </div>

        <div className="ai-badges">
          <span className="ai-local">Local model</span>
          <span className="ai-readonly">Read-only</span>
        </div>
      </header>

      <div className="ai-panel">

        <div className="ai-model-bar">
          <div className="ai-avatar">NS</div>

          <div>
            <strong>NetSentinel</strong>
            <p>Llama 3.2 3B · Ollama</p>
          </div>

          <button
            className="ai-clear"
            disabled={busy || voiceWorking}
            onClick={() => {
              setHistory([])
              setError('')
            }}
          >
            Clear chat
          </button>
        </div>

        <div className="ai-messages" ref={chatRef}>

          {history.length === 0 && !pending && (
            <div className="ai-welcome">
              <div className="ai-welcome-icon">NS</div>

              <h3>How can I help investigate your network?</h3>

              <p>
                Review device availability, firewall traffic,
                security incidents and anomaly reports using
                your collected network data.
              </p>
            </div>
          )}

          {history.map((message, index) => (
            <div className="ai-exchange" key={index}>

              <div className="ai-user-message">
                <span className="ai-message-label">
                  You
                </span>

                <p>{message.question}</p>
              </div>

              <div className="ai-assistant-message">
                <div className="ai-assistant-label">
                  <span className="ai-small-avatar">NS</span>
                  <strong>NetSentinel</strong>
                </div>

                <div className="ai-answer">
                  {message.answer}
                </div>

                <div className="ai-response-meta">
                  {message.recommendation_source === 'ai_selected'
                    ? 'AI-selected recommendations'
                    : 'Rule-based recommendations'}
                  {' · '}
                  {message.mode}
                </div>

                <SpeakButton text={message.answer} />

                <details className="ai-evidence">
                  <summary>View supporting evidence</summary>

                  <pre>
                    {JSON.stringify(message.evidence, null, 2)}
                  </pre>
                </details>
              </div>

            </div>
          ))}

          {pending && (
            <div className="ai-exchange">
              <div className="ai-user-message">
                <p>{pending}</p>
              </div>

              <div className="ai-processing">
                <span className="ai-pulse" />
                Investigating network evidence...
              </div>
            </div>
          )}

        </div>

        {error && (
          <div className="ai-error">{error}</div>
        )}

        <VoiceInput
          disabled={busy}
          onBusyChange={setVoiceWorking}
          onTranscript={text => setQuestion(text.slice(0, 800))}
        />

        <div className="ai-suggestions">

          <button
            disabled={busy || voiceWorking}
            onClick={() =>
              ask('Give me a summary of my network health.')
            }
          >
            Network health
          </button>

          <button
            disabled={busy || voiceWorking}
            onClick={() => ask('', true)}
          >
            Investigate latest incident
          </button>

          <button
            disabled={busy || voiceWorking}
            onClick={() =>
              ask('Summarize recent security anomalies.')
            }
          >
            Security anomalies
          </button>

        </div>

        <form
          className="ai-input-form"
          onSubmit={submit}
        >

          <input
            ref={inputRef}
            value={question}
            onChange={event =>
              setQuestion(event.target.value)
            }
            maxLength={800}
            disabled={busy || voiceWorking}
            placeholder="Ask about your network or security incidents..."
            aria-label="Ask NetSentinel AI"
          />

          <button
            type="submit"
            disabled={busy || voiceWorking || !question.trim()}
          >
            {busy ? 'Investigating...' : 'Send'}
          </button>

        </form>

        <div className="ai-footer">
          Local analysis · Verified telemetry · No automated changes
        </div>

      </div>

    </section>
  )
}