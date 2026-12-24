"""Sabaq Call: surah chunein, tilawat record karein, ghalti check karein.

Chalane se pehle:
1. pip install streamlit transformers torch soundfile
2. tanzil.net/download se "Simple Clean" text, format "Text (with aya numbers)",
   download karke is file ke saath quran-simple-clean.txt naam se rakhein.
3. streamlit run app.py
"""
import difflib
import io
import re
import urllib.request

import soundfile as sf
import streamlit as st
from transformers import pipeline


@st.cache_resource
def load_model():
    return pipeline(
        "automatic-speech-recognition",
        model="tarteel-ai/whisper-base-ar-quran",
        chunk_length_s=30,
    )


def normalize(text):
    """Harakat aur waqf ke nishan hata kar sirf huroof rakhta hai."""
    text = re.sub(r"[\u064B-\u065F\u0670\u06D6-\u06ED\u0640]", "", text)
    text = re.sub("[أإآٱ]", "ا", text)
    return text.replace("ى", "ي").split()


@st.cache_data
def load_quran():
    quran = {}
           url = "https://raw.githubusercontent.com/rizaumami/quran-epub/d96dab765d712634ba17d1550cd5d1dc15c25b36/src/quran/quran-simple-clean.txt"
    with io.TextIOWrapper(urllib.request.urlopen(url), encoding="utf-8") as f:
    with io.TextIOWrapper(urllib.request.urlopen(url), encoding="utf-8") as f:
        for line in f:
            parts = line.strip().split("|")
            if len(parts) != 3:
                continue
            sura, aya, text = int(parts[0]), int(parts[1]), parts[2]
            # Tanzil pehli ayat ke saath bismillah jorta hai (Surah 1 aur 9 ke siwa)
            if aya == 1 and sura not in (1, 9):
                text = " ".join(text.split()[4:])
            quran.setdefault(sura, {})[aya] = text
    return quran


def first_mistake(expected, heard):
    """Pehli ghalti ka (ayat, lafz) deta hai, ya None."""
    words = [w for _, w in expected]
    matcher = difflib.SequenceMatcher(a=words, b=heard, autojunk=False)
    for tag, i1, _, _, _ in matcher.get_opcodes():
        if tag != "equal":
            return expected[min(i1, len(expected) - 1)]
    return None


st.title("📞 Sabaq Call")

try:
    quran = load_quran()
except FileNotFoundError:
    st.error("quran-simple-clean.txt is folder mein rakhein (tanzil.net se).")
    st.stop()

sura = st.number_input("Surah number", 1, 114, 112)
last = max(quran[sura])
start = st.number_input("Kis ayat se", 1, last, 1)
end = st.number_input("Kis ayat tak", start, last, last)

audio = st.audio_input("Mic dabayein aur sabaq sunayein", sample_rate=16000)

if audio:
    data, rate = sf.read(io.BytesIO(audio.getvalue()), dtype="float32")
    if data.ndim > 1:
        data = data.mean(axis=1)

    with st.spinner("Ustad sun raha hai..."):
        result = load_model()({"raw": data, "sampling_rate": rate})

    heard = normalize(result["text"])
    expected = [(a, w) for a in range(start, end + 1) for w in normalize(quran[sura][a])]

    # Agar student ne shuru mein bismillah parhi ho to use chhor dein
    bismillah = normalize("بسم الله الرحمن الرحيم")
    if heard[:4] == bismillah and [w for _, w in expected[:4]] != bismillah:
        heard = heard[4:]

    mistake = first_mistake(expected, heard)

    if not heard:
        st.warning("Awaz samajh nahi aayi. Dobara record karein.")
    elif mistake is None:
        st.success("MashaAllah! Koi lafzi farq nahi mila.")
    else:
        aya = mistake[0]
        st.error(f"Ayat {aya} ke paas farq hai. Dobara parhein.")
        if st.toggle("Sahi ayat sunein"):
            st.audio(f"https://everyayah.com/data/Alafasy_128kbps/{sura:03d}{aya:03d}.mp3")

st.caption("Ye sirf lafz check karta hai, tajweed aur harakat nahi. AI ghalti kar sakta hai.")
st.caption("Quran text: [Tanzil.net](http://tanzil.net)")
