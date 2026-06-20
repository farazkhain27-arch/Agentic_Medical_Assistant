import { useState, useRef, useCallback } from "react";

/**
 * Wraps the browser's native Web Speech API (SpeechRecognition) for voice input.
 * Falls back gracefully (isSupported=false) on browsers without support (e.g. Firefox) —
 * the UI should hide the mic button and rely on text input only in that case.
 *
 * For production, consider swapping this for a server-side transcription call
 * (e.g. Whisper API) for more consistent cross-browser/accent accuracy.
 */
export function useVoiceInput() {
  const [isListening, setIsListening] = useState(false);
  const [transcript, setTranscript] = useState("");
  const [error, setError] = useState(null);
  const recognitionRef = useRef(null);

  const SpeechRecognition =
    typeof window !== "undefined" &&
    (window.SpeechRecognition || window.webkitSpeechRecognition);
  const isSupported = Boolean(SpeechRecognition);

  const start = useCallback(() => {
    if (!isSupported) {
      setError("Voice input is not supported in this browser. Please type your symptoms instead.");
      return;
    }
    setError(null);
    const recognition = new SpeechRecognition();
    recognition.continuous = true;
    recognition.interimResults = true;
    recognition.lang = "en-US";

    recognition.onresult = (event) => {
      let finalTranscript = "";
      for (let i = 0; i < event.results.length; i++) {
        finalTranscript += event.results[i][0].transcript + " ";
      }
      setTranscript(finalTranscript.trim());
    };

    recognition.onerror = (event) => {
      setError(`Voice input error: ${event.error}`);
      setIsListening(false);
    };

    recognition.onend = () => setIsListening(false);

    recognitionRef.current = recognition;
    recognition.start();
    setIsListening(true);
  }, [isSupported, SpeechRecognition]);

  const stop = useCallback(() => {
    recognitionRef.current?.stop();
    setIsListening(false);
  }, []);

  const reset = useCallback(() => setTranscript(""), []);

  return { isSupported, isListening, transcript, error, start, stop, reset };
}
