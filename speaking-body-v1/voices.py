"""Build independent sample-accurate test clips with the local eSpeak C interface."""

import os, ctypes as C, ctypes.util, json, wave, re
from pathlib import Path
import numpy as np


class Event(C.Structure):
    _fields_ = [(n, C.c_int) for n in ["type", "uid", "position", "length", "ms", "sample"]] + [
        ("user", C.c_void_p),
        ("id", C.c_uint64),
    ]


CB = C.CFUNCTYPE(C.c_int, C.POINTER(C.c_short), C.c_int, C.POINTER(Event))


class Synth:
    def __init__(self):
        s = self.s = C.CDLL(ctypes.util.find_library("espeak") or "libespeak.so.1")
        path = os.environ.get("ESPEAK_ROOT")
        self.hz = s.espeak_Initialize(2, 0, path.encode() if path else None, 0x8000)
        if self.hz < 1 or s.espeak_SetVoiceByName(b"en-us") != 0:
            raise RuntimeError("eSpeak en-us missing")
        self.call = CB(self.collect)
        s.espeak_SetSynthCallback(self.call)

    def collect(self, buf, n, events):
        if n:
            self.data.append(C.string_at(buf, n * 2))
        i = 0
        while events[i].type:
            e = events[i]
            if e.type == 1:
                self.events.append((e.position - 1, e.ms))
            i += 1
        return 0

    def say(self, phrase, rate):
        self.s.espeak_SetParameter(1, rate, 0)
        self.data = []
        self.events = []
        a = phrase.encode()
        if self.s.espeak_Synth(a, C.c_size_t(len(a) + 1), 0, 1, 0, 1, None, None):
            raise RuntimeError("synthesis failed")
        d = np.frombuffer(b"".join(self.data), dtype="<i2")
        return d, self.events


# A complete utterance is synthesized at once. Word marks are eSpeak callbacks.
LINES = [
    (
        "tell",
        "elder",
        "stand",
        "book",
        "When the wind fell, we crossed the bridge.",
        "The old gate was still open.",
        "I remember.",
        137,
    ),
    (
        "ask",
        "woman",
        "chair",
        "none",
        "Which path leads to the river?",
        "Should we turn back before it gets dark?",
        "The lower path.",
        149,
    ),
    (
        "teach",
        "man",
        "stand",
        "cup",
        "Watch how I hold this cup.",
        "First test the rim, then pour a little water.",
        "Just a little.",
        143,
    ),
    (
        "pray",
        "young",
        "floor",
        "none",
        "Give us patience to hear each other.",
        "Let peace remain in this house.",
        "And in our hearts.",
        129,
    ),
    (
        "scold",
        "man",
        "stand",
        "none",
        "Stop throwing stones near the window!",
        "You could hurt someone. Put them down!",
        "I will stop.",
        166,
    ),
    (
        "comfort",
        "woman",
        "chair",
        "none",
        "Take your time. We can wait.",
        "I will stay here with you.",
        "Thank you.",
        133,
    ),
]


def create():
    engine = Synth()
    for j, (kind, body, posture, item, one, two, reply, speed) in enumerate(LINES):
        y = np.zeros(10 * engine.hz)
        rows = []
        for k, (t, phrase) in enumerate(zip([0.57, 4.21, 8.43], [one, two, reply])):
            person = int(k == 2)
            who = body if not person else ("man" if body == "woman" else "woman")
            voice, pitch = {
                "woman": ("f3", 53),
                "man": ("m3", 39),
                "young": ("m4", 56),
                "elder": ("m1", 36),
            }[who]
            assert engine.s.espeak_SetVoiceByName(("en-us+" + voice).encode()) == 0
            engine.s.espeak_SetParameter(3, pitch, 0)
            raw, marks = engine.say(phrase, 160 if person else speed)
            samples = np.nonzero(abs(raw.astype(float)) > 100)[0]
            stop = samples[-1] + 1
            duration = stop / engine.hz
            print(kind, k, round(t + duration, 3), len(marks), phrase, flush=True)
            assert t + duration < [4.13, 8.21, 9.96][k]
            start = round(t * engine.hz)
            y[start : start + stop] += raw[:stop].astype(float) * (0.72 if not person else 0.64)
            words = list(re.finditer(r"[a-zA-Z]+", phrase))
            marks = [(pos, ms) for pos, ms in marks if 0 <= pos < len(phrase) and phrase[pos].isalpha()]
            assert len(words) == len(marks), (marks, words)
            for n, (pos, ms) in enumerate(marks):
                assert pos == words[n].start()
                end = marks[n + 1][1] / 1000 if n + 1 < len(marks) else duration
                rows.append(
                    dict(
                        word=words[n].group(),
                        start=round(t + ms * 0.001, 6),
                        end=round(t + end, 6),
                        who=person,
                    )
                )
        with wave.open("examples/" + kind + ".wav", "wb") as f:
            f.setparams((1, 2, engine.hz, 0, "NONE", ""))
            f.writeframes(np.rint(y).astype("<i2").tobytes())
        spec = dict(
            intent=kind,
            actors=[
                dict(body=body, posture=posture, carry=item),
                dict(body="woman" if body != "woman" else "man", posture=posture, carry="none"),
            ],
            words=rows,
        )
        Path("examples/" + kind + ".json").write_text(json.dumps(spec, indent=2) + "\n")


if __name__ == "__main__":
    create()
