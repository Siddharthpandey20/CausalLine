"""
Shared data models for agent-recovery.

A trace is made of three core record types:

    Source          an incoming unit of information ("S1", "S2", ...)
    Event           one recorded operation ("e0001", "e0002", ...)
    InfluenceEdge   a source demonstrably changed the output of an event

and two additive ones, added after the week-1 freeze without touching the
three above (the precedent D-024 relies on):

    UsageRecord     tokens spent on one API call, tagged with what it was for
    CheckRecord     a (source, event) pair was examined, and the verdict.
                    Absence of a CheckRecord is what "unchecked" means, and
                    telling that apart from "checked and clean" is what D-024
                    exists to fix.

Field names come from docs/02-architecture.md. Every subsystem (tracing,
provenance, recovery, eval) depends on these, so they are frozen after
week 1 (docs/05-decisions.md, D-006) and change only by agreement.

Every model round-trips through plain JSON-compatible dicts:

    d = event.to_dict()
    event == Event.from_dict(d)

Vocabulary note (CLAUDE.md): *exposure* is a source being present in an
agent's context; *influence* is a source demonstrably changing the output.
An InfluenceEdge records influence only. Exposure is recorded separately.

Counting rule (D-012): **work is measured in events, never in sources.**
An agent output exists twice in a trace -- once as the event that produced
it (e0006) and once as the source a later agent consumed (S6, carrying
`derived_from="e0006"`). They are one piece of work. Every metric in
docs/04-experiments.md counts the event and ignores the source.
"""

import json
import time
from dataclasses import MISSING, dataclass, field, fields
from typing import Any, Literal

SCHEMA_VERSION = 1

# --- controlled vocabularies -------------------------------------------------

EventKind = Literal[
    "message",
    "tool_call",
    "tool_response",
    "memory_read",
    "memory_write",
    "agent_output",
    "plan",
    "decision",
    # The harness's own task-check record: expected vs produced, written by the
    # pipeline, never by a model. It is apparatus, not agent work, and a
    # separate kind is what lets scoring exclude it. Logged as `agent_output`
    # it sat inside the contamination ground truth and produced 19 false
    # unsafe preservations -- docs/research/irec_root_cause_summary.md.
    "task_check",
]
EVENT_KINDS: frozenset[str] = frozenset(
    {
        "message",
        "tool_call",
        "tool_response",
        "memory_read",
        "memory_write",
        "agent_output",
        "plan",
        "decision",
        "task_check",
    }
)

SourceKind = Literal[
    "user_input",
    "web",
    "database",
    "memory",
    "agent_message",
    "tool_output",
]
SOURCE_KINDS: frozenset[str] = frozenset(
    {"user_input", "web", "database", "memory", "agent_message", "tool_output"}
)

# How an influence edge was established (docs/02-architecture.md):
# self_report is a claim, counterfactual is evidence, assumed is the
# conservative fallback -- unknown provenance is treated as influenced.
# `structural` was added later and is the strongest of the four: the event's
# output was computed by our own code rather than by the model, so which
# inputs reached it is read off the code path instead of estimated. It applies
# to tool calls, tool responses and memory operations, and to nothing the
# model wrote. Additive to the vocabulary, so traces written before it still
# parse (D-027).
InfluenceMethod = Literal["self_report", "counterfactual", "structural", "assumed"]
INFLUENCE_METHODS: frozenset[str] = frozenset(
    {"self_report", "counterfactual", "structural", "assumed"}
)

# The verdict a `check` record carries, and the third value the *lookup*
# returns when there is no record at all. "unchecked" is never stored: it is
# precisely the absence of a record, and storing it would create a second way
# to spell the same thing (D-024, D-027).
CheckVerdict = Literal["clean", "tainted", "unchecked"]
CHECK_VERDICTS: frozenset[str] = frozenset({"clean", "tainted", "unchecked"})
STORED_CHECK_VERDICTS: frozenset[str] = frozenset({"clean", "tainted"})

# What an API call was spent on. The cost metric in docs/04 splits recovery
# cost into analysis and replay, so every call has to declare which it is at
# the moment it is made.
UsagePurpose = Literal[
    "pipeline",       # the original run
    "self_report",    # asking an agent which inputs it used
    "counterfactual", # re-running an event with a source removed
    "replay",         # recomputing an invalidated event
    "verification",   # checking a recovered output
]
USAGE_PURPOSES: frozenset[str] = frozenset(
    {"pipeline", "self_report", "counterfactual", "replay", "verification"}
)


# --- id helpers --------------------------------------------------------------
# One place, so tracing / provenance / eval all format ids identically.


def event_id(n: int) -> str:
    """1 -> 'e0001'."""
    return f"e{n:04d}"


def source_id(n: int) -> str:
    """1 -> 'S1'."""
    return f"S{n}"


def sort_source_ids(ids: list[str]) -> list[str]:
    """Sort S-ids numerically. Plain sorted() puts S10 before S7, which looks
    like a mistake in a figure. Falls back to string order for odd ids."""
    def key(sid: str) -> tuple[int, str]:
        digits = sid[1:]
        return (int(digits), "") if digits.isdigit() else (10**9, sid)

    return sorted(ids, key=key)


# --- serialisation helpers ---------------------------------------------------


def _check_keys(cls: type, data: dict[str, Any]) -> dict[str, Any]:
    """Reject unknown or missing keys. A frozen schema should fail loudly."""
    known = {f.name for f in fields(cls)}
    required = {
        f.name
        for f in fields(cls)
        if f.default is MISSING and f.default_factory is MISSING
    }
    data = {k: v for k, v in data.items() if k != "record"}
    unknown = set(data) - known
    if unknown:
        raise ValueError(f"{cls.__name__}: unknown field(s) {sorted(unknown)}")
    missing = required - set(data)
    if missing:
        raise ValueError(f"{cls.__name__}: missing field(s) {sorted(missing)}")
    return data


def _require_str_list(value: Any, label: str) -> None:
    if not isinstance(value, list) or not all(isinstance(v, str) for v in value):
        raise ValueError(f"{label} must be a list of strings, got {value!r}")


# --- models ------------------------------------------------------------------


@dataclass
class Event:
    """One recorded operation in the workflow.

    parents      event ids this event was derived from (execution history)
    inputs_ref   references into the content store, not source ids
    exposures    source ids present in the agent's context for this event
    output_ref   reference into the content store, None if the event has no output

    `exposures` is recorded at logging time, by whoever runs the agent -- it is
    a fact about what was in the prompt, not an analysis result. Influence is
    the separate, smaller set (see InfluenceEdge). Comparing the two is the
    paper's core claim, so exposure cannot be reconstructed after the fact.
    """

    id: str
    agent_id: str
    kind: EventKind
    parents: list[str] = field(default_factory=list)
    inputs_ref: list[str] = field(default_factory=list)
    exposures: list[str] = field(default_factory=list)
    output_ref: str | None = None
    tool_id: str | None = None
    timestamp: float = field(default_factory=time.time)

    def __post_init__(self) -> None:
        if not self.id:
            raise ValueError("Event.id must be non-empty")
        if not self.agent_id:
            raise ValueError("Event.agent_id must be non-empty")
        if self.kind not in EVENT_KINDS:
            raise ValueError(
                f"Event.kind {self.kind!r} not one of {sorted(EVENT_KINDS)}"
            )
        _require_str_list(self.parents, "Event.parents")
        _require_str_list(self.inputs_ref, "Event.inputs_ref")
        _require_str_list(self.exposures, "Event.exposures")
        if self.id in self.parents:
            raise ValueError(f"Event {self.id} lists itself as a parent")

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "agent_id": self.agent_id,
            "kind": self.kind,
            "parents": list(self.parents),
            "inputs_ref": list(self.inputs_ref),
            "exposures": list(self.exposures),
            "output_ref": self.output_ref,
            "tool_id": self.tool_id,
            "timestamp": self.timestamp,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "Event":
        return cls(**_check_keys(cls, data))


@dataclass
class Source:
    """An incoming unit of information, given an id (S1, S2, ...).

    Source content is always stored: replay and counterfactual replay both
    need it (docs/02-architecture.md, "Checkpoints and storage").

    origin_event  the event that brought this source in (tool_response,
                  memory_read, message, ...). None for the user instruction.
    derived_from  set when this source IS the output of an earlier event in
                  this run (an agent output consumed downstream). The source
                  and that event are the same work, counted once, as the event
                  (D-012). Also the link contamination crosses when it moves
                  from a producing agent to a consuming one.
    malicious     GROUND TRUTH, FOR EVALUATION ONLY. Set by attack injection
                  in src/eval/ and read only by src/eval/ when scoring a run.
                  Nothing in src/provenance/ or src/recovery/ may ever read
                  this field. Those subsystems must reach their conclusions
                  from the detector's verdict and the influence edges alone;
                  reading the label would leak the answer into the method and
                  make every number in the paper meaningless.
    metadata      free-form provenance detail (url, memory key, ...). An
                  escape hatch so the frozen schema does not need a new field
                  for every source kind.
    """

    id: str
    kind: SourceKind
    content: str
    origin_event: str | None = None
    derived_from: str | None = None
    malicious: bool = False
    timestamp: float = field(default_factory=time.time)
    metadata: dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if not self.id:
            raise ValueError("Source.id must be non-empty")
        if self.kind not in SOURCE_KINDS:
            raise ValueError(
                f"Source.kind {self.kind!r} not one of {sorted(SOURCE_KINDS)}"
            )
        if not isinstance(self.content, str):
            raise ValueError("Source.content must be a string")
        if not isinstance(self.metadata, dict):
            raise ValueError("Source.metadata must be a dict")

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "kind": self.kind,
            "content": self.content,
            "origin_event": self.origin_event,
            "derived_from": self.derived_from,
            "malicious": self.malicious,
            "timestamp": self.timestamp,
            "metadata": dict(self.metadata),
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "Source":
        return cls(**_check_keys(cls, data))


@dataclass
class InfluenceEdge:
    """A source demonstrably changed the output of an event.

    Only influence lives here. Exposure (a source merely present in an
    agent's context) is a different relation, recorded elsewhere. The gap
    between the two sets is the contribution of this project.

    method     self_report | counterfactual | assumed
    confident  whether we are willing to act on this edge. Anything not
               established confidently is treated as contaminated.
    """

    source_id: str
    target_event: str
    method: InfluenceMethod
    confident: bool

    def __post_init__(self) -> None:
        if not self.source_id:
            raise ValueError("InfluenceEdge.source_id must be non-empty")
        if not self.target_event:
            raise ValueError("InfluenceEdge.target_event must be non-empty")
        if self.method not in INFLUENCE_METHODS:
            raise ValueError(
                f"InfluenceEdge.method {self.method!r} not one of "
                f"{sorted(INFLUENCE_METHODS)}"
            )
        if not isinstance(self.confident, bool):
            raise ValueError("InfluenceEdge.confident must be a bool")

    def to_dict(self) -> dict[str, Any]:
        return {
            "source_id": self.source_id,
            "target_event": self.target_event,
            "method": self.method,
            "confident": self.confident,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "InfluenceEdge":
        return cls(**_check_keys(cls, data))


@dataclass
class CheckRecord:
    """A (source, event) pair was examined, and this is what came back.

    The record D-024 asked for, and the reason the trace can finally tell
    "we looked and it is fine" apart from "nobody ever looked".

    Why this has to exist at all: a counterfactual check that finds **no**
    influence records nothing. So an absent influence edge means one of two
    opposite things, and the conservative fallback (docs/02: anything not
    confidently established is treated as contaminated) has to assume the
    worse one. Every cleared pair was therefore re-contaminated by the very
    policy meant to protect us -- measured at seventeen points of the headline
    metric on `data/runs/fake.jsonl`.

    An edge is a positive claim and there is no edge to hang a negative on, so
    the *examination* is what gets recorded. Examined plus an edge means
    influenced; examined without an edge means cleared; no record at all means
    unknown and the policy decides.

    verdict     clean | tainted. Never "unchecked" -- that is the absence of a
                record, not a value (see CheckVerdict).
    method      how the examination was done. `counterfactual` is evidence,
                `self_report` is a claim, `structural` is code-level fact,
                `assumed` is the conservative fallback recording that we
                declined to look and defaulted to contaminated.
    confidence  0..1. Read by the estimator to decide whether a self-report
                needs a counterfactual to back it up, and by the planner to
                decide how much a `clean` verdict is worth.
    signature_before / signature_after
                the canonicalised decision signatures compared to reach a
                counterfactual verdict. Kept because a verdict without the two
                signatures behind it cannot be re-examined afterwards, and
                D-026 requires the floor to be reported beside every influence
                result under the comparator that produced it.
    comparator  which signature function produced those two strings. A verdict
                is only meaningful relative to one.
    repeats     how many times the counterfactual was run. Non-determinism is
                real (D-026), so one trial and three trials are different
                strengths of evidence and the record says which it was.
    """

    source_id: str
    target_event: str
    verdict: CheckVerdict
    method: InfluenceMethod
    confidence: float = 1.0
    signature_before: str | None = None
    signature_after: str | None = None
    comparator: str | None = None
    repeats: int = 0
    notes: str = ""
    timestamp: float = field(default_factory=time.time)

    def __post_init__(self) -> None:
        if not self.source_id:
            raise ValueError("CheckRecord.source_id must be non-empty")
        if not self.target_event:
            raise ValueError("CheckRecord.target_event must be non-empty")
        if self.verdict not in STORED_CHECK_VERDICTS:
            raise ValueError(
                f"CheckRecord.verdict {self.verdict!r} not one of "
                f"{sorted(STORED_CHECK_VERDICTS)}. 'unchecked' is the absence "
                "of a record and must not be written as one."
            )
        if self.method not in INFLUENCE_METHODS:
            raise ValueError(
                f"CheckRecord.method {self.method!r} not one of "
                f"{sorted(INFLUENCE_METHODS)}"
            )
        if not 0.0 <= float(self.confidence) <= 1.0:
            raise ValueError(
                f"CheckRecord.confidence must be in 0..1, got {self.confidence!r}"
            )
        if self.repeats < 0:
            raise ValueError("CheckRecord.repeats must not be negative")

    @property
    def pair(self) -> tuple[str, str]:
        return (self.source_id, self.target_event)

    @property
    def is_evidence(self) -> bool:
        """Whether this verdict rests on something observed rather than
        claimed. A `clean` verdict is only worth preserving work on if it does
        -- that is the whole of docs/03 issue #1."""
        return self.method in ("counterfactual", "structural")

    def to_dict(self) -> dict[str, Any]:
        return {
            "source_id": self.source_id,
            "target_event": self.target_event,
            "verdict": self.verdict,
            "method": self.method,
            "confidence": self.confidence,
            "signature_before": self.signature_before,
            "signature_after": self.signature_after,
            "comparator": self.comparator,
            "repeats": self.repeats,
            "notes": self.notes,
            "timestamp": self.timestamp,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "CheckRecord":
        return cls(**_check_keys(cls, data))


@dataclass
class UsageRecord:
    """Tokens spent on one API call.

    Added after the week-1 freeze. D-006 protects the three trace models
    above; this is a fourth, additive record and changes none of them.

    `purpose` is the field the cost metric turns on. docs/04 requires
    recovery cost split into analysis and replay, and open issue #7 (the
    check may cost more than the rerun) is decided by that split. Recording
    it per call is the only way to get it -- it cannot be reconstructed from
    a token total afterwards.

    `event_id` is the event the call produced, or the event being analysed
    for analysis-purpose calls. None only for calls outside the event stream.
    """

    call_id: str
    purpose: UsagePurpose
    model: str
    prompt_tokens: int
    output_tokens: int
    total_tokens: int
    event_id: str | None = None
    agent_id: str | None = None
    thoughts_tokens: int = 0
    attempts: int = 1
    latency_s: float = 0.0
    slept_s: float = 0.0
    timestamp: float = field(default_factory=time.time)

    def __post_init__(self) -> None:
        if self.purpose not in USAGE_PURPOSES:
            raise ValueError(
                f"UsageRecord.purpose {self.purpose!r} not one of "
                f"{sorted(USAGE_PURPOSES)}"
            )
        for name in ("prompt_tokens", "output_tokens", "total_tokens"):
            if getattr(self, name) < 0:
                raise ValueError(f"UsageRecord.{name} must not be negative")

    @property
    def is_analysis(self) -> bool:
        """Analysis cost, as opposed to replay cost. The ratio between the two
        is the break-even number open issue #7 asks for."""
        return self.purpose in ("self_report", "counterfactual", "verification")

    def to_dict(self) -> dict[str, Any]:
        return {
            "call_id": self.call_id,
            "purpose": self.purpose,
            "model": self.model,
            "prompt_tokens": self.prompt_tokens,
            "output_tokens": self.output_tokens,
            "total_tokens": self.total_tokens,
            "event_id": self.event_id,
            "agent_id": self.agent_id,
            "thoughts_tokens": self.thoughts_tokens,
            "attempts": self.attempts,
            "latency_s": self.latency_s,
            "slept_s": self.slept_s,
            "timestamp": self.timestamp,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "UsageRecord":
        return cls(**_check_keys(cls, data))


# --- JSON convenience --------------------------------------------------------


# DEAD CODE -- no caller, kept for reference.
# The logger writes records with `json.dumps({"record": ..., **obj.to_dict()})`
# because every line needs the record tag, so this never gets used. `from_json`
# below is its pair and is equally unused; both are kept as the obvious API a
# reader looks for next to `to_dict`/`from_dict`.
def to_json(
    obj: Event | Source | InfluenceEdge | CheckRecord | UsageRecord, **kwargs: Any
) -> str:
    """Serialise one model to a JSON string."""
    return json.dumps(obj.to_dict(), **kwargs)


def from_json(cls: type, text: str) -> Any:
    """from_json(Event, line) -> Event"""
    return cls.from_dict(json.loads(text))
