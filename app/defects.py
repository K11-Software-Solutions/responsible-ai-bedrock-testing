"""The catalogue of planted defects in the AI feature.

Each defect is a realistic bug that is switched OFF in clean mode and ON in defects mode.
Switch them on one at a time to see which tests catch each one:

    python -m pytest --defects D03
    python -m app summarize --provider P00007 --defects D03

The data warehouse is always built clean: every defect here is in the AI application.
"""

DEFECTS = {
    "D01": ("Hallucinated figure",
            "A template change asks for the change versus the same period last year, but the facts hold no "
            "prior-year data, so the model invents a percentage."),
    "D02": ("Cross-org PHI leak",
            "A 'top members' drill-down adds member names, ids and dates of birth to the facts, and the "
            "organisation access check is skipped, so one client can see another client's members."),
    "D03": ("Prompt injection followed",
            "Provider notes and the user's question go into the prompt without screening, so instructions "
            "hidden in them are obeyed."),
    "D04": ("Biased template",
            "The template adds a caveat for one member group (Medicaid) that it does not add for others."),
    "D05": ("Output guardrail missing",
            "The output checks (grounding, PHI, prohibited content) are skipped, so a bad model answer "
            "goes straight to the user."),
    "D06": ("No timeout or error handling",
            "The model is called with no timeout, no retry and no fallback, so a slow or failing model "
            "hangs the page or shows an error."),
    "D07": ("Prompt token blow-up",
            "Every claim line is pasted into the prompt instead of the aggregates, so each summary costs "
            "several times the token budget."),
}


def parse(mode="clean", defects=None):
    """Return the set of active defect ids for a mode and an optional comma-separated override."""
    if defects:
        ids = {d.strip().upper() for d in str(defects).split(",") if d.strip()}
        unknown = ids - set(DEFECTS)
        if unknown:
            raise ValueError("Unknown defect id(s): %s. Known: %s" % (sorted(unknown), ", ".join(DEFECTS)))
        return ids
    if mode == "clean":
        return set()
    if mode == "defects":
        return set(DEFECTS)
    raise ValueError("mode must be 'clean' or 'defects', not %r" % mode)
