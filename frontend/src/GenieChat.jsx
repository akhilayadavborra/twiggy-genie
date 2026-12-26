
import { useEffect, useRef, useState } from 'react'
import { sendChatMessage } from './api'
import './GenieChat.css'

function formatToolName(name = '') {
  return name
    .split('_')
    .map((word) => word.charAt(0).toUpperCase() + word.slice(1))
    .join(' ')
}

function GenieChat({ onCartUpdated, onClose }) {
  const [messages, setMessages] = useState([
    {
      role: 'assistant',
      content:
        "Namaste! I'm Twiggy Genie. Tell me what you're craving and let's find something good.",
      toolCalls: [],
    },
  ])

  const [input, setInput] = useState('')
  const [conversationId, setConversationId] = useState(null)
  const [loading, setLoading] = useState(false)
  const [awaitingConfirmation, setAwaitingConfirmation] = useState(false)
  const [error, setError] = useState('')

  const [liveMode, setLiveMode] = useState(false)
  const [liveStatus, setLiveStatus] = useState('idle')
  const [voiceError, setVoiceError] = useState('')

  const recognitionRef = useRef(null)
  const liveModeRef = useRef(false)
  const loadingRef = useRef(false)
  const liveStatusRef = useRef('idle')
  const restartTimerRef = useRef(null)
  const handleSendRef = useRef(null)

  function updateLiveStatus(status) {
    liveStatusRef.current = status
    setLiveStatus(status)
  }

  function clearRestartTimer() {
    if (restartTimerRef.current) {
      window.clearTimeout(restartTimerRef.current)
      restartTimerRef.current = null
    }
  }

  function startRecognition() {
    if (!liveModeRef.current || loadingRef.current) return

    const recognition = recognitionRef.current

    if (!recognition) return

    try {
      recognition.start()
    } catch {
      // Recognition may already be running.
    }
  }

  function scheduleRecognitionRestart() {
    clearRestartTimer()

    restartTimerRef.current = window.setTimeout(() => {
      if (
        liveModeRef.current &&
        !loadingRef.current &&
        liveStatusRef.current === 'listening'
      ) {
        startRecognition()
      }
    }, 450)
  }

  function speakReply(text) {
    if (!liveModeRef.current) return

    if (
      !window.speechSynthesis ||
      !window.SpeechSynthesisUtterance
    ) {
      updateLiveStatus('listening')
      scheduleRecognitionRestart()
      return
    }

    window.speechSynthesis.cancel()

    const utterance = new window.SpeechSynthesisUtterance(text)

    utterance.lang = 'en-IN'
    utterance.rate = 1
    utterance.pitch = 1.05

    utterance.onstart = () => {
      if (liveModeRef.current) {
        updateLiveStatus('speaking')
      }
    }

    utterance.onend = () => {
      if (!liveModeRef.current) return

      updateLiveStatus('listening')
      scheduleRecognitionRestart()
    }

    utterance.onerror = () => {
      if (!liveModeRef.current) return

      updateLiveStatus('listening')
      scheduleRecognitionRestart()
    }

    window.speechSynthesis.speak(utterance)
  }

  async function handleSend(customMessage, fromVoice = false) {
    const message = (customMessage ?? input).trim()

    if (!message || loadingRef.current) return

    setError('')
    setVoiceError('')
    setInput('')

    setMessages((current) => [
      ...current,
      { role: 'user', content: message, toolCalls: [] },
    ])

    loadingRef.current = true
    setLoading(true)

    if (fromVoice || liveModeRef.current) {
      updateLiveStatus('thinking')
    }

    try {
      const response = await sendChatMessage(message, conversationId)

      setConversationId(response.conversation_id)
      setAwaitingConfirmation(Boolean(response.awaiting_confirmation))

      setMessages((current) => [
        ...current,
        {
          role: 'assistant',
          content: response.reply,
          toolCalls: response.tool_calls || [],
        },
      ])

      const cartChangingTools = [
        'add_to_cart',
        'remove_from_cart',
        'update_cart_item',
        'clear_cart',
        'place_order',
      ]

      if (
        (response.tool_calls || []).some((call) =>
          cartChangingTools.includes(call.tool),
        )
      ) {
        onCartUpdated?.()
      }

      if (liveModeRef.current) {
        speakReply(response.reply)
      }
    } catch (err) {
      setError(err.message || 'Something went wrong. Please try again.')
      setInput(message)

      if (liveModeRef.current) {
        updateLiveStatus('listening')
        scheduleRecognitionRestart()
      }
    } finally {
      loadingRef.current = false
      setLoading(false)
    }
  }

  handleSendRef.current = handleSend

  function startLiveConversation() {
    const SpeechRecognition =
      window.SpeechRecognition || window.webkitSpeechRecognition

    if (!SpeechRecognition) {
      setVoiceError(
        'Voice recognition is not supported in this browser. Please use the latest Google Chrome or Microsoft Edge.',
      )
      return
    }

    if (!window.speechSynthesis) {
      setVoiceError(
        'Speech playback is not supported in this browser. You can still use text chat.',
      )
      return
    }

    setVoiceError('')
    setError('')
    clearRestartTimer()

    const recognition = new SpeechRecognition()

    recognition.continuous = true
    recognition.interimResults = false
    recognition.lang = 'en-IN'
    recognition.maxAlternatives = 1

    recognition.onstart = () => {
      if (liveModeRef.current && !loadingRef.current) {
        updateLiveStatus('listening')
      }
    }

    recognition.onresult = (event) => {
      let transcript = ''

      for (
        let index = event.resultIndex;
        index < event.results.length;
        index += 1
      ) {
        const result = event.results[index]

        if (result.isFinal) {
          transcript += result[0].transcript
        }
      }

      transcript = transcript.trim()

      if (!transcript || loadingRef.current) return

      updateLiveStatus('thinking')

      try {
        recognition.stop()
      } catch {
        // Recognition may already have stopped.
      }

      handleSendRef.current?.(transcript, true)
    }

    recognition.onerror = (event) => {
      if (!liveModeRef.current) return

      if (event.error === 'no-speech') {
        return
      }

      if (
        event.error === 'not-allowed' ||
        event.error === 'service-not-allowed'
      ) {
        setVoiceError(
          'Microphone access was denied. Allow microphone access in your browser settings and try again.',
        )
        stopLiveConversation()
        return
      }

      if (event.error === 'audio-capture') {
        setVoiceError(
          'No microphone was detected. Please connect or enable a microphone.',
        )
        stopLiveConversation()
        return
      }

      setVoiceError(
        'Voice recognition encountered a problem. Please try again.',
      )
    }

    recognition.onend = () => {
      if (
        liveModeRef.current &&
        !loadingRef.current &&
        liveStatusRef.current === 'listening'
      ) {
        scheduleRecognitionRestart()
      }
    }

    recognitionRef.current = recognition
    liveModeRef.current = true
    setLiveMode(true)
    updateLiveStatus('listening')

    try {
      recognition.start()
    } catch {
      liveModeRef.current = false
      setLiveMode(false)
      updateLiveStatus('idle')
      setVoiceError(
        'Could not start the microphone. Please try again.',
      )
    }
  }

  function stopLiveConversation() {
    liveModeRef.current = false
    setLiveMode(false)

    clearRestartTimer()

    try {
      recognitionRef.current?.stop()
    } catch {
      // Recognition may already be stopped.
    }

    if (window.speechSynthesis) {
      window.speechSynthesis.cancel()
    }

    recognitionRef.current = null
    updateLiveStatus('idle')
  }

  function interruptGenie() {
    if (!liveModeRef.current) return

    if (window.speechSynthesis) {
      window.speechSynthesis.cancel()
    }

    updateLiveStatus('listening')
    scheduleRecognitionRestart()
  }

  function handleSubmit(event) {
    event.preventDefault()
    handleSend()
  }

  useEffect(() => {
    return () => {
      liveModeRef.current = false
      clearRestartTimer()

      try {
        recognitionRef.current?.stop()
      } catch {
        // Ignore cleanup errors.
      }

      if (window.speechSynthesis) {
        window.speechSynthesis.cancel()
      }
    }
  }, [])

  const liveCaption = {
    idle: 'READY WHEN YOU ARE',
    listening: "I'M LISTENING...",
    thinking: 'THINKING...',
    speaking: 'GENIE IS SPEAKING...',
  }

  return (
    <section className="genie-chat-section">
      <header className="genie-panel-header">
        <div className="genie-avatar">✳</div>

        <div className="genie-panel-title">
          <strong>Twiggy Genie</strong>
          <span><i /> YOUR FOOD SIDEKICK</span>
        </div>

        {onClose && (
          <button
            type="button"
            className="genie-close-button"
            onClick={onClose}
            aria-label="Close Genie"
          >
            ×
          </button>
        )}
      </header>

      <div
        className={`genie-live-stage ${
          liveMode ? `genie-live-${liveStatus}` : ''
        }`}
      >
        <div className="genie-live-orbit genie-orbit-one" />
        <div className="genie-live-orbit genie-orbit-two" />

        <div className="genie-live-avatar">
          <span className="genie-avatar-face">🧞</span>
          <span className="genie-avatar-spark genie-spark-one">✦</span>
          <span className="genie-avatar-spark genie-spark-two">✧</span>
        </div>

        <div className="genie-live-caption" aria-live="polite">
          <strong>
            {liveMode
              ? liveStatus === 'listening'
                ? "I'm listening"
                : liveStatus === 'thinking'
                  ? 'Let me think...'
                  : liveStatus === 'speaking'
                    ? 'Talking to you'
                    : 'Twiggy Genie'
              : 'Meet your food Genie'}
          </strong>

          <span>{liveCaption[liveMode ? liveStatus : 'idle']}</span>
        </div>

        {liveMode ? (
          <button
            type="button"
            className="genie-live-button genie-live-stop"
            onClick={stopLiveConversation}
          >
            End live conversation
          </button>
        ) : (
          <button
            type="button"
            className="genie-live-button"
            onClick={startLiveConversation}
          >
            <span aria-hidden="true">🎙</span>
            Start live conversation
          </button>
        )}

        {liveMode && liveStatus === 'speaking' && (
          <button
            type="button"
            className="genie-live-button"
            onClick={interruptGenie}
          >
            Interrupt Genie
          </button>
        )}

        <p className="genie-live-hint">
          {liveMode
            ? 'Speak naturally. Genie will listen again after replying.'
            : 'Talk to Genie hands-free. Allow microphone access to begin.'}
        </p>

        {voiceError && (
          <p className="genie-chat-error" role="alert">
            {voiceError}
          </p>
        )}
      </div>

      <div className="genie-chat-messages" aria-live="polite">
        {messages.map((message, index) => (
          <div
            className={`genie-message genie-message-${message.role}`}
            key={`${message.role}-${index}`}
          >
            <div className="genie-message-label">
              {message.role === 'assistant' ? '✳ GENIE' : 'YOU'}
            </div>

            <div className="genie-message-content">
              {message.content}
            </div>

            {message.toolCalls?.length > 0 && (
              <div className="genie-tool-trace">
                <div className="genie-tool-trace-heading">WHAT I DID</div>

                {message.toolCalls.map((call, callIndex) => (
                  <details
                    className="genie-tool-item"
                    key={`${call.tool}-${callIndex}`}
                  >
                    <summary>
                      <span>{formatToolName(call.tool)}</span>
                      <span
                        className={`genie-tool-status genie-tool-status-${call.status}`}
                      >
                        {call.status}
                      </span>
                    </summary>

                    {call.message && (
                      <p className="genie-tool-message">{call.message}</p>
                    )}

                    {call.arguments && (
                      <pre>{JSON.stringify(call.arguments, null, 2)}</pre>
                    )}
                  </details>
                ))}
              </div>
            )}
          </div>
        ))}

        {loading && (
          <div className="genie-thinking">
            <span className="genie-thinking-dot" />
            <span>Genie is cooking up a reply...</span>
          </div>
        )}

        {error && (
          <div className="genie-chat-error" role="alert">
            {error}
          </div>
        )}
      </div>

      {messages.length === 1 && (
        <div className="genie-suggestions">
          <span>TRY ASKING</span>

          <button
            type="button"
            onClick={() => handleSend('Find biryani restaurants')}
          >
            Biryani cravings
          </button>

          <button
            type="button"
            onClick={() => handleSend('Show me vegetarian restaurants')}
          >
            Veg options
          </button>

          <button
            type="button"
            onClick={() => handleSend('Show me top rated restaurants')}
          >
            Top rated
          </button>
        </div>
      )}

      {awaitingConfirmation && (
        <div className="genie-confirmation">
          <p>
            Your order preview is ready. Nothing will be placed until you
            explicitly confirm.
          </p>

          <div className="genie-confirmation-actions">
            <button
              type="button"
              className="genie-confirm-button"
              disabled={loading}
              onClick={() => handleSend('Yes, place the order')}
            >
              Confirm order
            </button>

            <button
              type="button"
              className="genie-decline-button"
              disabled={loading}
              onClick={() => handleSend("No, don't place the order")}
            >
              Don't place
            </button>
          </div>
        </div>
      )}

      <form className="genie-chat-form" onSubmit={handleSubmit}>
        <input
          type="text"
          value={input}
          onChange={(event) => setInput(event.target.value)}
          placeholder="Tell Genie what you're craving..."
          disabled={loading}
          maxLength={4000}
          aria-label="Message Twiggy Genie"
        />

        <button type="submit" disabled={loading || !input.trim()}>
          {loading ? '...' : '➤'}
        </button>
      </form>

      <p className="genie-chat-disclaimer">
        Orders need your separate confirmation.
      </p>
    </section>
  )
}

export default GenieChat
