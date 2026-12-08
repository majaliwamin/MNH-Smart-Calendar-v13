"""Regression tests for CRARA speech-to-text error handling."""
import base64

import pytest

from app.class_rep import voice


def test_transcription_retries_one_temporary_upstream_failure(monkeypatch):
    calls = []
    monkeypatch.setenv("MNH_CLASSREP_CLOUDFLARE_ACCOUNT_ID", "test-account")
    monkeypatch.setenv("MNH_CLASSREP_CLOUDFLARE_API_KEY", "test-key")

    def run(model, payload, timeout):
        calls.append((model, payload, timeout))
        if len(calls) == 1:
            raise voice.VoiceError("temporary provider outage", 503)
        return {"text": "The test transcription."}

    monkeypatch.setattr(voice, "_run", run)
    monkeypatch.setattr(voice.time, "sleep", lambda _: None)

    result = voice.transcribe(b"fake-webm-audio", "audio/webm", "sample.webm", "EN")

    assert result == "The test transcription."
    assert len(calls) == 2
    assert calls[0][2] == 14
    assert calls[0][1]["audio"] == base64.b64encode(b"fake-webm-audio").decode("ascii")


def test_transcription_does_not_retry_permanent_provider_rejection(monkeypatch):
    calls = []

    def run(model, payload, timeout):
        calls.append(model)
        raise voice.VoiceError("provider rejected audio", 502)

    monkeypatch.setattr(voice, "_run", run)

    with pytest.raises(voice.VoiceError, match="provider rejected audio"):
        voice.transcribe(b"fake-webm-audio", "audio/webm", "sample.webm", "EN")

    assert len(calls) == 1


def test_audio_filename_extension_maps_to_its_actual_media_type():
    assert voice._normalize_transcribe_content_type("", "question.ogg") == "audio/ogg"
    assert voice._normalize_transcribe_content_type("", "question.m4a") == "audio/mp4"
    assert voice._normalize_transcribe_content_type("", "question.wav") == "audio/wav"


def test_cloudflare_error_summary_extracts_provider_code_and_message():
    body = b'{"success":false,"errors":[{"code":10001,"message":"Invalid audio input"}]}'
    summary = voice._cloudflare_error_summary(body)
    assert "10001" in summary
    assert "Invalid audio input" in summary
