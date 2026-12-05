"""
Hidayah AI - Audio Player Component
Custom Streamlit component that auto-advances, distinguishes Tilawah vs. Translation,
syncs theme into the iframe, and provides accessible loop/speed controls.
"""

import streamlit as st
from components.audio_player import audio_player


def _build_playlist(ayahs: list[dict], audio_mode: str) -> list[dict]:
    """Build structured playlist tracks for the frontend audio component."""
    playlist = []

    for i, a in enumerate(ayahs):
        tracks: list[dict] = []
        if audio_mode == "Urdu Translation Only":
            if a.get("audio_ur"):
                tracks.append({
                    "url": a["audio_ur"],
                    "kind": "translation",
                    "label": "Urdu Translation · Shamshad Ali Khan",
                })
        elif audio_mode == "English Translation Only":
            if a.get("audio_en"):
                tracks.append({
                    "url": a["audio_en"],
                    "kind": "translation",
                    "label": "English Translation · Ibrahim Walk",
                })
        else:
            if a.get("audio_url"):
                tracks.append({
                    "url": a["audio_url"],
                    "kind": "tilawah",
                    "label": "Tilawah · Mishary Rashid Alafasy",
                })
            if audio_mode == "Arabic + English Translation" and a.get("audio_en"):
                tracks.append({
                    "url": a["audio_en"],
                    "kind": "translation",
                    "label": "English Translation · Ibrahim Walk",
                })
            elif audio_mode == "Arabic + Urdu Translation" and a.get("audio_ur"):
                tracks.append({
                    "url": a["audio_ur"],
                    "kind": "translation",
                    "label": "Urdu Translation · Shamshad Ali Khan",
                })

        playlist.append({
            "idx": i,
            "tracks": tracks,
            "urls": [t["url"] for t in tracks],
            "surah": a.get("surah_name", ""),
            "ayahNum": a.get("number_in_surah", 0),
            "mode": audio_mode,
        })
    return playlist


def render_audio_player(ayahs: list[dict], current_index: int = 0):
    """Render the audio player and sync ayah index from the frontend."""
    if not ayahs:
        return

    audio_mode = st.session_state.get("audio_mode", "Arabic (Mishary Rashid)")
    is_playing = st.session_state.get("is_playing", False)
    theme = st.session_state.get("theme", "parchment")
    idx = min(current_index, len(ayahs) - 1)

    value = audio_player(
        playlist=_build_playlist(ayahs, audio_mode),
        start_index=idx,
        is_playing=is_playing,
        theme=theme,
        key="audio_player",
    )

    if isinstance(value, dict):
        new_idx = value.get("ayahIndex")
        new_playing = value.get("isPlaying")
        should_rerun = False

        if isinstance(new_idx, (int, float)):
            new_idx = int(new_idx)
            if new_idx != st.session_state.get("current_ayah_index", 0):
                st.session_state.current_ayah_index = new_idx
                st.session_state.last_ayah = new_idx
                st.session_state.inspected_ayah_index = new_idx
                st.session_state._scroll_to_ayah = new_idx
                should_rerun = True

        if isinstance(new_playing, bool) and new_playing != st.session_state.get("is_playing", False):
            st.session_state.is_playing = new_playing
            should_rerun = True

        if should_rerun:
            st.rerun()
