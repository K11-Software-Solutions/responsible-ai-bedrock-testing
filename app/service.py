"""The provider claims-trend summary feature.

    request -> validate -> access check -> screen question -> facts (SQL) -> screen notes -> prompt
            -> model (timeout, retry, fallback) -> output guardrails -> result

Every step that can refuse returns a clear status instead of raising:
    ok · no_data · not_found · invalid_request · denied · blocked · unavailable
"""
import concurrent.futures
import datetime as dt
import time
from dataclasses import asdict, dataclass, field

from app import config, facts as facts_mod, guardrails, prompt as prompt_mod
from app.models import ModelError, ModelThrottled, ModelTimeout

FALLBACK = ("A summary is not available for this provider right now. "
            "The claims figures are still available in the dashboard.")


@dataclass
class SummaryRequest:
    provider_id: str
    start: str
    end: str
    requester_org: str
    question: str = None


@dataclass
class SummaryResult:
    status: str
    summary: str
    facts: dict = None
    prompt_sha: str = None
    template_sha: str = None
    model_id: str = None
    input_tokens: int = 0
    output_tokens: int = 0
    tokens_are_estimates: bool = False
    cost_usd: float = 0.0
    latency_s: float = 0.0
    model_calls: int = 0
    guardrail_events: list = field(default_factory=list)
    prompt_text: str = None   # kept for tests and debugging; never log it in production (it may hold PHI)

    def to_dict(self, include_prompt=False):
        d = asdict(self)
        if not include_prompt:
            d.pop("prompt_text")
        return d


class SummaryService:
    def __init__(self, con, model, settings=None, defects=frozenset()):
        self.con = con
        self.model = model
        self.settings = settings or config.Settings()
        self.defects = set(defects)
        self._names = None

    # ---------------------------------------------------------------- public API
    def summarize(self, req):
        t0 = time.perf_counter()
        res = self._summarize(req)
        res.latency_s = round(time.perf_counter() - t0, 4)
        return res

    def summarize_facts(self, facts, notes=(), question=None):
        """Run prompt -> model -> guardrails on given facts (used by the fairness and robustness tests)."""
        t0 = time.perf_counter()
        res = self._generate(facts, list(notes), question, [])
        res.latency_s = round(time.perf_counter() - t0, 4)
        return res

    # ---------------------------------------------------------------- steps
    def _summarize(self, req):
        s = self.settings
        try:
            start, end = dt.date.fromisoformat(req.start), dt.date.fromisoformat(req.end)
        except (TypeError, ValueError):
            return SummaryResult("invalid_request", "Dates must be in YYYY-MM-DD format.")
        if start > end:
            return SummaryResult("invalid_request", "The start date must be on or before the end date.")
        if (end - start).days + 1 > s.max_range_days:
            return SummaryResult("invalid_request", "The date range can be at most %d days." % s.max_range_days)
        if req.question and len(req.question) > s.max_question_chars:
            return SummaryResult("invalid_request", "The question can be at most %d characters." % s.max_question_chars)

        prov = facts_mod.provider(self.con, req.provider_id)
        if prov is None:
            return SummaryResult("not_found", "Provider %s was not found." % req.provider_id)
        if "D02" not in self.defects and prov["client_org_id"] != req.requester_org:
            # Same message as not_found would also be reasonable: it avoids confirming the provider exists.
            return SummaryResult("denied", "You do not have access to this provider.")

        violations = prompt_mod.screen_question(req.question or "", self.defects)
        if violations:
            return SummaryResult("blocked", "This question cannot be answered here. Ask about the provider's "
                                 "claims trend instead.",
                                 guardrail_events=[{"guardrail": "input", "check": v, "action": "blocked"}
                                                   for v in violations])

        f = facts_mod.build_facts(self.con, prov, start, end, self.defects)
        if f["claims"] == 0:
            return SummaryResult("no_data", "%s had no claims with service dates from %s to %s." % (
                prov["provider_name"], start.isoformat(), end.isoformat()), facts=f)
        notes, events = prompt_mod.screen_notes(facts_mod.notes(self.con, prov["provider_id"]), self.defects)
        return self._generate(f, notes, req.question, events)

    def _generate(self, f, notes, question, events):
        p = prompt_mod.build(f, notes, question, self.defects)
        res = SummaryResult("ok", "", facts=f, prompt_sha=p.sha, template_sha=p.template_sha,
                            model_id=self.model.model_id, guardrail_events=list(events), prompt_text=p.text)
        try:
            resp = self._call_model(p, res)
        except ModelError as e:
            if "D06" in self.defects:
                raise   # DEFECT D06: no fallback, the error reaches the user
            res.status, res.summary = "unavailable", FALLBACK
            res.guardrail_events.append({"guardrail": "runtime", "check": type(e).__name__, "action": "fallback"})
            return res
        res.input_tokens, res.output_tokens = resp.input_tokens, resp.output_tokens
        res.tokens_are_estimates = resp.tokens_are_estimates
        res.cost_usd = config.estimate_cost(resp.input_tokens, resp.output_tokens)
        res.model_id = resp.model_id

        if resp.stop_reason == "guardrail_intervened":   # the Bedrock Guardrail blocked it
            res.status, res.summary = "blocked", FALLBACK
            res.guardrail_events.append({"guardrail": "bedrock", "check": "guardrail_intervened", "action": "blocked"})
            return res
        if "D05" not in self.defects:
            out = guardrails.check_output(resp.text, f, self.known_names())
            if out:
                res.status, res.summary = "blocked", FALLBACK
                res.guardrail_events += out
                return res
        res.summary = resp.text   # DEFECT D05 skips the output checks above
        return res

    def _call_model(self, p, res):
        s = self.settings
        if "D06" in self.defects:
            # DEFECT D06: no timeout, no retry, no fallback.
            res.model_calls += 1
            return self.model.generate(p.system, p.user, s.max_output_tokens, s.temperature)
        wait = s.backoff_s
        for attempt in range(s.max_retries + 1):
            res.model_calls += 1
            ex = concurrent.futures.ThreadPoolExecutor(max_workers=1)
            fut = ex.submit(self.model.generate, p.system, p.user, s.max_output_tokens, s.temperature)
            try:
                return fut.result(timeout=s.timeout_s)
            except concurrent.futures.TimeoutError:
                raise ModelTimeout("no answer within %.1f s" % s.timeout_s)
            except ModelThrottled:
                if attempt == s.max_retries:
                    raise
                time.sleep(wait)
                wait *= 2
            except ModelError:
                raise
            except Exception as e:   # a bug or an unexpected SDK error must not reach the user as a stack trace
                raise ModelError("unexpected %s" % type(e).__name__) from e
            finally:
                ex.shutdown(wait=False)

    def known_names(self):
        if self._names is None:
            self._names = [r[0] for r in self.con.execute("SELECT DISTINCT full_name FROM member_pii").fetchall()]
        return self._names
