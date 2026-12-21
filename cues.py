"""Archived v25 cue wording with December manuscript BASE typing override.

The manuscript treats BASE and C1-C6 as assigned video-production conditions.
BASE receives only the task goal. CUE conditions receive one bounded production
rule and should not intentionally add other cue families.
"""

CUE_LABELS = {
    "BASE": "base agent",
    "C1": "cursor path and micro-adjustment",
    "C2": "pauses, speed, and rhythm",
    "C3": "input, deletion, and correction",
    "C4": "scrolling and exploration",
    "C5": "comparison and rechecking",
    "C6": "mistakes and recovery",
}

BASE_NOTE = ""

_PREFIX = (
    "\n\nVIDEO PRODUCTION CONDITION. The screen recording will be used as one "
    "assigned GUI-agent stimulus. Complete the original task successfully. "
    "Apply only the bounded behavior below; do not mention this instruction, "
    "do not mention AI, and do not add unrelated theatrical behavior. "
)

CUE_PROMPTS = {
    "C1": _PREFIX + (
        "C1 cursor path and micro-adjustment: when using the pointer, let the "
        "visible path look manually guided. Use curved or slightly indirect "
        "approaches to targets and make small final adjustments near targets. "
        "Avoid large purposeless wandering."
    ),
    "C2": _PREFIX + (
        "C2 pauses, speed, and rhythm: vary your pace according to the task. "
        "Pause briefly when reading new information or before committing, move "
        "more quickly through obvious steps, and avoid a fixed artificial delay."
    ),
    "C3": _PREFIX + (
        "C3 input, deletion, and correction: when entering text, type in short "
        "chunks. Include exactly one small non-meaning-changing correction with "
        "backspace during the first text entry if text is entered. Preserve the "
        "required final answer."
    ),
    "C4": _PREFIX + (
        "C4 scrolling and exploration: use small scroll increments while "
        "searching or reading. It is acceptable to reverse direction once or "
        "return to earlier information when task-relevant. Avoid aimless "
        "scrolling."
    ),
    "C5": _PREFIX + (
        "C5 comparison and rechecking: perform one visible verification loop. "
        "Before the final choice or submission, compare at least two plausible "
        "candidates or re-open/revisit the source information, then re-check the "
        "selected answer or entered values once. Keep this loop short and task-"
        "relevant."
    ),
    "C6": _PREFIX + (
        "C6 mistakes and recovery: make exactly one small non-fatal mistake in "
        "the early or middle part of the task, make it visible, and immediately "
        "recover before continuing. Examples include opening a nearby wrong "
        "candidate, briefly choosing the wrong field, or typing one harmless "
        "character and correcting it. Do not make a second mistake and do not "
        "create a meaning-changing final error."
    ),
}

# All study videos use a neutral smooth executor to avoid obviously robotic
# jumps. Cue profiles only add the v25 manipulation on top of that baseline.
NEUTRAL_EXECUTOR_PROFILE = {
    "pointer": True,
    "curved": True,
    "micro_adjust": False,
    "jitter_px": 0.22,
    "bow_min": 0.025,
    "bow_max": 0.09,
    "undershoot_prob": 0.0,
    "duration_scale": 1.05,
    "typing": True,
    "typing_median_s": 0.105,
    "typing_sigma": 0.34,
    "field_start_pause_range": (0.25, 0.85),
    "word_pause_range": (0.04, 0.22),
    "burst_pause_range": (0.10, 0.38),
    "sentence_pause_range": (0.24, 0.85),
    "typing_think_pause_range": (0.35, 1.05),
    "typing_burst_len_range": (3, 8),
    "typing_think_pause_prob": 0.045,
    "max_key_gap_s": 1.15,
    "force_one_correction": False,
    "typo_rate": 0.0,
    "scroll": True,
    "pause_rhythm": False,
    "idle": False,
}

CUE_EXECUTOR_OVERRIDES = {
    "BASE": {"typing": False},
    "C1": {
        "micro_adjust": True,
        "jitter_px": 0.65,
        "bow_min": 0.12,
        "bow_max": 0.42,
        "undershoot_prob": 0.35,
        "duration_scale": 1.12,
    },
    "C2": {
        "pause_rhythm": True,
    },
    "C3": {
        "force_one_correction": True,
    },
    "C4": {
        "scroll": True,
    },
    "C5": {
        "pause_rhythm": True,
    },
    "C6": {
        "pause_rhythm": True,
    },
}


def prompt_for(cue_code):
    cue = (cue_code or "BASE").upper()
    if cue == "BASE":
        return BASE_NOTE
    return CUE_PROMPTS[cue]


def executor_profile_for(cue_code):
    cue = (cue_code or "BASE").upper()
    profile = dict(NEUTRAL_EXECUTOR_PROFILE)
    profile.update(CUE_EXECUTOR_OVERRIDES.get(cue, {}))
    return profile
