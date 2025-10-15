import React, { useState, useRef } from "react";
import "./App.css";

// --- Icons ---
const SendIcon = (props) => (
  <svg
    {...props}
    xmlns="http://www.w3.org/2000/svg"
    width="24"
    height="24"
    viewBox="0 0 24 24"
    fill="none"
    stroke="currentColor"
    strokeWidth="2"
    strokeLinecap="round"
    strokeLinejoin="round"
  >
    <path d="m22 2-7 20-4-9-9-4Z" />
    <path d="M22 2 11 13" />
  </svg>
);

const UploadIcon = (props) => (
  <svg
    {...props}
    xmlns="http://www.w3.org/2000/svg"
    width="24"
    height="24"
    viewBox="0 0 24 24"
    fill="none"
    stroke="currentColor"
    strokeWidth="2"
    strokeLinecap="round"
    strokeLinejoin="round"
  >
    <path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4" />
    <polyline points="17 8 12 3 7 8" />
    <line x1="12" x2="12" y1="3" y2="15" />
  </svg>
);

export default function App() {
  const [transcript, setTranscript] = useState(
    "Upload an audio file to begin transcription."
  );
  const [audioUrl, setAudioUrl] = useState(null);
  const fileInputRef = useRef(null);
  const audioRef = useRef(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [wordTimestamps, setWordTimestamps] = useState([]);

  const uploadBlob = async (file, filename) => {
    setLoading(true);
    setError(null);
    setWordTimestamps([]);
    setTranscript("Transcribing audio... this may take a moment.");

    const form = new FormData();
    form.append("audio_file", file, filename);

    try {
      const res = await fetch("http://localhost:8000/transcribe/", {
        method: "POST",
        body: form,
      });

      if (!res.ok) {
        const errorBody = await res.json().catch(() => ({
          detail: `HTTP Status: ${res.status}`,
        }));
        throw new Error(errorBody.detail || `Server returned status ${res.status}`);
      }

      const j = await res.json();
      setTranscript(j.transcription_text || "No text returned.");

      if (j.full_result?.segments) {
        const allWords = j.full_result.segments.flatMap(segment =>
          segment.words?.map(word => ({
            ...word,
            start: parseFloat(word.start.toFixed(1)),
            end: parseFloat(word.end.toFixed(1)),
          })) || []
        );
        setWordTimestamps(allWords);
      } else {
        setWordTimestamps([]);
      }
    } catch (e) {
      console.error(e);
      setTranscript("An error occurred during transcription.");
      setError(e.message);
    } finally {
      setLoading(false);
    }
  };

  const handleFileChange = async (e) => {
    const file = e.target.files[0];
    if (!file) return;

    setAudioUrl(URL.createObjectURL(file));
    await uploadBlob(file, file.name);
  };

  const handleWordClick = (startTime) => {
    if (audioRef.current) {
      audioRef.current.currentTime = startTime;
      audioRef.current.play();
    }
  };

  return (
    <div className="app-container">
      <h1 className="header">Whisper Transcriber</h1>

      <div className="card">
        <h2 className="card-title">Upload Audio File</h2>
        <div className="file-upload-section">
          <label htmlFor="file-upload" className="file-upload-label">
            <UploadIcon className="file-upload-icon" />
            <span>
              {fileInputRef.current?.files[0]?.name ||
                "Click here or drag an audio file to upload"}
            </span>
            <input
              id="file-upload"
              type="file"
              accept="audio/*"
              ref={fileInputRef}
              onChange={handleFileChange}
              className="sr-only"
            />
          </label>
        </div>
      </div>

      {loading && (
        <div className="status-box status-loading">
          <div className="spinner"></div>
          <span>{transcript}</span>
        </div>
      )}

      {error && (
        <div className="status-box status-error">
          <strong>Error:</strong> {error}
        </div>
      )}

      {audioUrl && !loading && (
        <div className="audio-player-box">
          <h4>Audio Playback:</h4>
          <audio
            controls
            src={audioUrl}
            ref={audioRef}
            className="audio-player"
          />
        </div>
      )}

      <div className="transcript-box">
        {wordTimestamps.length > 0 ? (
          <p style={{ fontSize: 18, lineHeight: 1.8 }}>
            {wordTimestamps.map((word, index) => (
              <span
                key={index}
                className="word-span"
                onClick={() => handleWordClick(word.start)}
              >
                <span className="word-time">{word.start.toFixed(1)}s</span>
                {word.word}
              </span>
            ))}
          </p>
        ) : (
          <p className="transcript-fallback">{transcript}</p>
        )}
      </div>
    </div>
  );
}
