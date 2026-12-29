"""The route of a patient: which step is next. Pure rules without a database, so they are easy to test and to explain.

card -> measurements -> risk -> blood test -> both eyes -> doctor
"""
STEPS = ("card", "measurements", "risk", "blood", "eyes", "doctor")
PREDIABETES, DIABETES = 5.7, 6.5  # HbA1c, %


def blood_result(tests: list[float]) -> str:
    """One value of 6.5 or more must be confirmed by a second test."""
    if not tests:
        return "waiting"
    if len(tests) == 1:
        if tests[0] < PREDIABETES:
            return "normal"
        return "prediabetes" if tests[0] < DIABETES else "repeat"
    return "diabetes" if min(tests[:2]) >= DIABETES else "unclear"


def route(visit: dict) -> dict:
    """Return the state of every step, the current step (None if the visit is finished) and a short reason.

    visit: diabetes_known, measurements, risk, blood_tests (list of HbA1c), eyes (dict OD/OS), decision.
    """
    state = dict.fromkeys(STEPS, "later")
    state["card"] = "done"

    def stop(step, reason):
        """The visit waits at this step. None means that it is finished, and the steps left are not needed."""
        if step:
            state[step] = "now"
        else:
            state.update({s: "skipped" for s in STEPS if state[s] == "later"})
        return {"steps": state, "current": step, "reason": reason}

    if visit["measurements"] is None:
        return stop("measurements", "Enter the measurements.")
    state["measurements"] = "done"

    needs_eyes, reason = True, "Diabetes is already diagnosed, so both eyes are checked."
    if visit["diabetes_known"]:
        state["risk"] = state["blood"] = "skipped"
    else:
        risk = visit["risk"]
        state["risk"] = "done" if risk else "skipped"  # the model is only for adults from 20
        if risk and not risk["high"]:
            return stop(None, "The risk is low. No blood test at this visit.")
        blood = blood_result(visit["blood_tests"])
        if blood == "waiting":
            return stop("blood", "The risk is raised. Send the patient to a blood test." if risk
                        else "The risk model is only for people from 20 years. Send the patient to a blood test.")
        if blood == "repeat":
            return stop("blood", "HbA1c is 6.5% or more. Repeat the test to confirm it.")
        state["blood"] = "done"
        if blood == "normal":
            return stop(None, "HbA1c is below 5.7%. The visit is finished.")
        needs_eyes = blood == "diabetes"
        reason = {"diabetes": "Two tests are 6.5% or more, so both eyes are checked.",
                  "prediabetes": "HbA1c is from 5.7% to 6.4%. The doctor decides what to do.",
                  "unclear": "The two tests do not agree. The doctor decides what to do."}[blood]

    if needs_eyes:
        if len(visit["eyes"]) < 2:
            return stop("eyes", reason)
        state["eyes"] = "done"
        reason = "Both photos are ready. The doctor checks the result."
    else:
        state["eyes"] = "skipped"
    if visit["decision"] is None:
        return stop("doctor", reason)
    state["doctor"] = "done"
    return stop(None, "The doctor made a decision. The visit is finished.")
