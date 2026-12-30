import { useEffect, useRef, useState } from 'react'

type VoiceInputProps = {
  disabled: boolean
  onTranscript: (text: string) => void
  onBusyChange: (busy: boolean) => void
}

type Phase =
  'idle' |
  'starting' |
  'recording' |
  'transcribing'


async function convertToWav(blob: Blob): Promise<Blob> {

  const context = new AudioContext()

  try {
    const decoded = await context.decodeAudioData(
      await blob.arrayBuffer()
    )

    const rate = 16000

    const length = Math.min(
      rate * 15,
      Math.round(decoded.duration * rate)
    )

    if (length < 1) {
      throw new Error('Empty recording')
    }

    const offline = new OfflineAudioContext(
      1,
      length,
      rate
    )

    const source = offline.createBufferSource()

    source.buffer = decoded
    source.connect(offline.destination)
    source.start()

    const rendered = await offline.startRendering()

    const samples = rendered.getChannelData(0)

    const buffer = new ArrayBuffer(
      44 + samples.length * 2
    )

    const view = new DataView(buffer)

    function writeString(offset: number, value: string) {
      for (let i = 0; i < value.length; i++) {
        view.setUint8(offset + i, value.charCodeAt(i))
      }
    }

    writeString(0, 'RIFF')
    view.setUint32(4, buffer.byteLength - 8, true)

    writeString(8, 'WAVE')
    writeString(12, 'fmt ')

    view.setUint32(16, 16, true)
    view.setUint16(20, 1, true)
    view.setUint16(22, 1, true)
    view.setUint32(24, rate, true)
    view.setUint32(28, rate * 2, true)
    view.setUint16(32, 2, true)
    view.setUint16(34, 16, true)

    writeString(36, 'data')

    view.setUint32(40, samples.length * 2, true)

    for (let i = 0; i < samples.length; i++) {

      const sample = Math.max(
        -1,
        Math.min(1, samples[i])
      )

      view.setInt16(
        44 + i * 2,
        sample < 0
          ? sample * 32768
          : sample * 32767,
        true
      )
    }

    return new Blob(
      [buffer],
      { type: 'audio/wav' }
    )

  } finally {
    await context.close()
  }
}


export function VoiceInput({
  disabled,
  onTranscript,
  onBusyChange
}: VoiceInputProps) {

  const [phase, setPhase] = useState<Phase>('idle')
  const [message, setMessage] = useState('')

  const recorderRef = useRef<MediaRecorder | null>(null)

  const streamRef = useRef<MediaStream | null>(null)

  const timerRef = useRef<
    ReturnType<typeof setTimeout> | null
  >(null)

  const mountedRef = useRef(true)

  useEffect(() => {

    mountedRef.current = true

    return () => {

      mountedRef.current = false

      if (timerRef.current !== null) {
        clearTimeout(timerRef.current)
      }

      const recorder = recorderRef.current

      if (recorder && recorder.state !== 'inactive') {
        recorder.onstop = null
        recorder.stop()
      }

      streamRef.current?.getTracks().forEach(
        track => track.stop()
      )
    }

  }, [])


  function stopRecording() {

    if (timerRef.current !== null) {
      clearTimeout(timerRef.current)
      timerRef.current = null
    }

    const recorder = recorderRef.current

    if (recorder?.state === 'recording') {
      recorder.stop()
    }
  }


  async function startRecording() {

    if (phase !== 'idle' || disabled) return

    setMessage('')
    setPhase('starting')
    onBusyChange(true)

    try {

      if (
        !navigator.mediaDevices?.getUserMedia ||
        typeof MediaRecorder === 'undefined'
      ) {
        throw new Error('Microphone recording is unavailable')
      }

      const stream = await navigator.mediaDevices.getUserMedia({
        audio: true
      })

      if (!mountedRef.current) {
        stream.getTracks().forEach(track => track.stop())
        return
      }

      streamRef.current = stream

      const recorder = new MediaRecorder(stream)

      recorderRef.current = recorder

      const chunks: Blob[] = []

      let failed = false

      recorder.ondataavailable = event => {
        if (event.data.size > 0) {
          chunks.push(event.data)
        }
      }

      recorder.onerror = () => {

        failed = true

        stream.getTracks().forEach(
          track => track.stop()
        )

        setMessage('Microphone recording failed')
        setPhase('idle')
        onBusyChange(false)
      }

      recorder.onstop = async () => {

        stream.getTracks().forEach(
          track => track.stop()
        )

        if (failed || !mountedRef.current) return

        setPhase('transcribing')
        setMessage('Transcribing locally...')

        try {

          const recording = new Blob(chunks, {
            type: recorder.mimeType
          })

          const wav = await convertToWav(recording)

          const response = await fetch(
            '/api/assistant/transcribe',
            {
              method: 'POST',
              headers: {
                'Content-Type': 'audio/wav'
              },
              body: wav
            }
          )

          const result = await response.json()

          if (!response.ok) {
            throw new Error(
              result.detail || 'Transcription failed'
            )
          }

          if (mountedRef.current) {
            onTranscript(result.transcript)
            setMessage('Review your command before sending.')
          }

        } catch (error) {

          if (mountedRef.current) {
            setMessage(
              error instanceof Error
                ? error.message
                : 'Transcription failed'
            )
          }

        } finally {

          if (mountedRef.current) {
            setPhase('idle')
            onBusyChange(false)
          }
        }
      }

      recorder.start()

      setPhase('recording')
      setMessage('Listening...')

      timerRef.current = setTimeout(
        stopRecording,
        14000
      )

    } catch (error) {

      streamRef.current?.getTracks().forEach(
        track => track.stop()
      )

      setMessage(
        error instanceof Error
          ? error.message
          : 'Unable to access microphone'
      )

      setPhase('idle')
      onBusyChange(false)
    }
  }


  return (
    <div className="voice-controls">

      <button
        type="button"
        className={
          `voice-button ${
            phase === 'recording' ? 'voice-recording' : ''
          }`
        }
        disabled={
          disabled ||
          phase === 'starting' ||
          phase === 'transcribing'
        }
        onClick={
          phase === 'recording'
            ? stopRecording
            : startRecording
        }
      >

        {phase === 'recording'
          ? '■ Stop recording'
          : phase === 'transcribing'
            ? 'Transcribing...'
            : phase === 'starting'
              ? 'Starting microphone...'
              : '🎙 Speak command'}

      </button>

      <span className="voice-status" role="status">
        {message || 'Local speech recognition'}
      </span>

    </div>
  )
}


export function SpeakButton({ text }: { text: string }) {

  const [speaking, setSpeaking] = useState(false)
  const [error, setError] = useState('')

  function speak() {

    setError('')

    if (!('speechSynthesis' in window)) {
      setError('Speech playback is unavailable')
      return
    }

    const synthesis = window.speechSynthesis

    if (speaking) {
      synthesis.cancel()
      setSpeaking(false)
      return
    }

    const voice = synthesis.getVoices().find(
      item =>
        item.localService &&
        item.lang.toLowerCase().startsWith('en')
    )

    if (!voice) {
      setError('No local English voice available')
      return
    }

    synthesis.cancel()

    const utterance = new SpeechSynthesisUtterance(text)

    utterance.voice = voice
    utterance.lang = voice.lang
    utterance.rate = 1
    utterance.pitch = 1

    utterance.onend = () => setSpeaking(false)

    utterance.onerror = event => {

      setSpeaking(false)

      if (
        event.error !== 'canceled' &&
        event.error !== 'interrupted'
      ) {
        setError('Speech playback failed')
      }
    }

    setSpeaking(true)

    synthesis.speak(utterance)
  }

  return (
    <div className="voice-playback">

      <button
        type="button"
        className="voice-button"
        onClick={speak}
      >
        {speaking ? '■ Stop speaking' : '🔊 Listen'}
      </button>

      {error && (
        <span className="voice-status">{error}</span>
      )}

    </div>
  )
}