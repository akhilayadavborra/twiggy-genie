import { useCallback, useEffect, useRef, useState } from 'react'
import { sendChatMessage } from './api'
import './GenieVoiceAgent.css'

const SpeechRecognition =
  window.SpeechRecognition || window.webkitSpeechRecognition

const WAKE_WORD = /\bhey\s+(genie|jenny|genii)\b/i
const GOODBYE =
  /\b(bye genie|goodbye genie|that's all genie|thats all genie)\b/i

const CART_TOOLS = [
  'add_to_cart',
  'update_cart',
  'remove_from_cart',
  'clear_cart',
  'place_order',
]

export default function GenieVoiceAgent({ onCartUpdated }) {
  const [active, setActive] = useState(false)
  const [status, setStatus] = useState('standby')
  const [message, setMessage] = useState('Say “Hey Genie” to get started.')
  const [error, setError] = useState('')
  const [supported, setSupported] = useState(true)

  const recognitionRef = useRef(null)
  const activeRef = useRef(false)
  const listeningRef = useRef(false)
  const speakingRef = useRef(false)
  const sendingRef = useRef(false)
  const restartingRef = useRef(false)
  const conversationIdRef = useRef(null)
  const restartTimerRef = useRef(null)
  const mountedRef = useRef(false)

  const stopSpeaking = useCallback(() => {
    window.speechSynthesis?.cancel()
    speakingRef.current = false
  }, [])

  const startListening = useCallback(() => {
    const recognition = recognitionRef.current

    if (!recognition || listeningRef.current || !mountedRef.current) {
      return
    }

    try {
      recognition.start()
      listeningRef.current = true
      restartingRef.current = false
    } catch {
      // The browser may still be stopping the previous recognition session.
      listeningRef.current = false
    }
  }, [])

  const scheduleListeningRestart = useCallback(() => {
    if (!mountedRef.current || restartingRef.current) return

    restartingRef.current = true
    window.clearTimeout(restartTimerRef.current)

    restartTimerRef.current = window.setTimeout(() => {
      restartingRef.current = false
      startListening()
    }, 350)
  }, [startListening])

  const speak = useCallback(
    (text) => {
      if (!text || !window.speechSynthesis) {
        setStatus('listening')
        setMessage('Go ahead. I’m listening.')
        return
      }

      stopSpeaking()

      const utterance = new SpeechSynthesisUtterance(text)
      utterance.lang = 'en-IN'
      utterance.rate = 1
      utterance.pitch = 1

      utterance.onstart = () => {
        speakingRef.current = true
        setStatus('speaking')
        setMessage('Genie is speaking. You can interrupt naturally.')
      }

      utterance.onend = () => {
        speakingRef.current = false

        if (activeRef.current) {
          setStatus('listening')
          setMessage('I’m listening. What else would you like?')
        }
      }

      utterance.onerror = () => {
        speakingRef.current = false

        if (activeRef.current) {
          setStatus('listening')
          setMessage('I’m listening.')
        }
      }

      window.speechSynthesis.speak(utterance)
    },
    [stopSpeaking],
  )

  const endConversation = useCallback(
    (announce = true) => {
      activeRef.current = false
      setActive(false)
      setStatus('standby')
      conversationIdRef.current = null
      sendingRef.current = false
      stopSpeaking()

      if (announce) {
        setMessage('Goodbye! Say “Hey Genie” whenever you need me.')
      } else {
        setMessage('Say “Hey Genie” to get started.')
      }
    },
    [stopSpeaking],
  )

  const handleMessage = useCallback(
    async (spokenText) => {
      const cleanText = spokenText.trim()
      if (!cleanText || sendingRef.current) return

      if (GOODBYE.test(cleanText)) {
        endConversation(true)
        return
      }

      sendingRef.current = true
      setStatus('thinking')
      setMessage('Let me think about that.')

      try {
        const response = await sendChatMessage(
          cleanText,
          conversationIdRef.current,
        )

        conversationIdRef.current = response.conversation_id || null

        const toolCalls = response.tool_calls || []

        if (
          toolCalls.some((call) => CART_TOOLS.includes(call.tool))
        ) {
          onCartUpdated?.()
        }

        speak(response.reply || 'I’m sorry, I could not generate a reply.')
      } catch (err) {
        speak(err.message || 'Sorry, something went wrong. Please try again.')
      } finally {
        sendingRef.current = false
      }
    },
    [endConversation, onCartUpdated, speak],
  )

  useEffect(() => {
    mountedRef.current = true

    if (!SpeechRecognition) {
      setSupported(false)
      setError(
        'Voice recognition is not supported in this browser. Please use the latest Google Chrome.',
      )
      return () => {
        mountedRef.current = false
      }
    }

    const recognition = new SpeechRecognition()
    recognition.lang = 'en-IN'
    recognition.continuous = true
    recognition.interimResults = true
    recognition.maxAlternatives = 1

    recognition.onstart = () => {
      listeningRef.current = true
      setError('')
    }

    recognition.onresult = (event) => {
      let finalTranscript = ''
      let interimTranscript = ''

      for (let i = event.resultIndex; i < event.results.length; i += 1) {
        const transcript = event.results[i][0].transcript.trim()

        if (event.results[i].isFinal) {
          finalTranscript += `${transcript} `
        } else {
          interimTranscript += `${transcript} `
        }
      }

      const heardText = `${finalTranscript} ${interimTranscript}`.trim()

      // If the user starts talking while Genie is speaking, stop the audio.
      // The browser's speech recognizer remains active to capture the interruption.
      if (speakingRef.current && interimTranscript.trim()) {
        stopSpeaking()
        setStatus('listening')
        setMessage('I’m listening.')
      }

      if (!activeRef.current) {
        const wakeMatch = heardText.match(WAKE_WORD)

        if (wakeMatch) {
          activeRef.current = true
          setActive(true)
          setStatus('listening')
          setError('')
          setMessage('Hi! I’m listening. What are you craving today?')

          const remainingText = heardText
            .replace(WAKE_WORD, '')
            .trim()

          if (remainingText && finalTranscript.trim()) {
            handleMessage(remainingText)
          } else {
            speak('Hi! I’m Genie. What are you craving today?')
          }
        }

        return
      }

      if (finalTranscript.trim()) {
        const finalText = finalTranscript.trim()

        if (GOODBYE.test(finalText)) {
          endConversation(true)
          return
        }

        if (!sendingRef.current) {
          handleMessage(finalText)
        }
      }
    }

    recognition.onerror = (event) => {
      listeningRef.current = false

      if (event.error === 'not-allowed' || event.error === 'service-not-allowed') {
        setError(
          'Microphone access is blocked. Allow microphone access for this site in Chrome settings, then refresh the page.',
        )
        return
      }

      if (event.error === 'audio-capture') {
        setError('No microphone was detected. Check your microphone connection.')
        return
      }

      if (event.error === 'network') {
        setError('Speech recognition needs an internet connection. Check your connection.')
      } else if (event.error !== 'no-speech' && event.error !== 'aborted') {
        setError(`Voice recognition encountered a problem (${event.error}).`)
      }
    }

    recognition.onend = () => {
      listeningRef.current = false

      if (mountedRef.current) {
        scheduleListeningRestart()
      }
    }

    recognitionRef.current = recognition
    startListening()

    return () => {
      mountedRef.current = false
      window.clearTimeout(restartTimerRef.current)
      stopSpeaking()

      try {
        recognition.stop()
      } catch {
        // Recognition may already be stopped.
      }

      listeningRef.current = false
      recognitionRef.current = null
    }
  }, [
    endConversation,
    handleMessage,
    scheduleListeningRestart,
    speak,
    startListening,
    stopSpeaking,
  ])

  if (!supported) {
    return (
      <div className="genie-voice-error" role="status">
        {error}
      </div>
    )
  }

  return (
    <>
      {error && (
        <div className="genie-voice-error" role="status">
          {error}
        </div>
      )}

      {active && (
        <div className="genie-voice-backdrop">
          <section
            className="genie-voice-window"
            role="dialog"
            aria-modal="true"
            aria-label="Genie Voice Agent"
          >
            <button
              className="genie-voice-close"
              type="button"
              onClick={() => endConversation(false)}
              aria-label="Close voice agent"
            >
              ×
            </button>

            <span className="genie-voice-eyebrow">YOUR VOICE COMPANION</span>
            <h2>Hey, I’m <span>Genie.</span></h2>

            <div className={`genie-voice-orb ${status}`}>
              <div className="genie-voice-orb-inner">
                <span>✳</span>
              </div>
            </div>

            <p className="genie-voice-status">
              {status === 'thinking'
                ? 'Thinking…'
                : status === 'speaking'
                  ? 'Speaking'
                  : 'Listening'}
            </p>

            <p className="genie-voice-message">{message}</p>

            <p className="genie-voice-hint">
              Speak naturally. Say “Bye Genie” to finish.
            </p>

            <button
              type="button"
              className="genie-voice-end"
              onClick={() => endConversation(true)}
            >
              End conversation
            </button>
          </section>
        </div>
      )}
    </>
  )
}