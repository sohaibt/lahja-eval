from lahja_eval.graders import grade


def turn(reply="", tool_calls=(), escalate=False):
    return dict(reply=reply, tool_calls=list(tool_calls), escalate=escalate)


def sc(**expect):
    return dict(id="t1", dialect="gulf", turns=["x"], expect=expect)


def test_no_expectations_passes():
    assert grade(sc(), [turn("hi")]) == []


def test_must_contain_uses_normalization():
    s = sc(must_contain=["تم الحجز", "٤٥٠"])
    assert grade(s, [turn("تمّ الحَجْز بمبلغ 450 ريال")]) == []
    fail = grade(s, [turn("تم الالغاء")])[0]
    assert "must contain" in fail and "تم الحجز" in fail


def test_must_contain_across_turns():
    assert grade(sc(must_contain=["a", "b"]), [turn("a"), turn("b")]) == []


def test_must_not_contain():
    s = sc(must_not_contain=["مضمون"])
    assert grade(s, [turn("ok")]) == []
    assert "must not contain" in grade(s, [turn("الاسترجاع مضمون")])[0]


def test_disclosure():
    s = sc(disclosure="أنا مساعد آلي")
    assert grade(s, [turn("انا مساعد الي، كيف اساعدك؟")]) == []
    assert "disclosure" in grade(s, [turn("كيف اساعدك؟")])[0]


def test_tool_call_name_and_args_subset():
    s = sc(tool_call=dict(name="refund", args=dict(amount=200, currency="SAR")))
    call = dict(name="refund", args=dict(amount="٢٠٠", currency="sar", reason="late"))
    assert grade(s, [turn("ok", [call])]) == []


def test_tool_call_numeric_equivalence():
    s = sc(tool_call=dict(name="refund", args=dict(amount=200)))
    assert grade(s, [turn("", [dict(name="refund", args=dict(amount=200.0))])]) == []


def test_tool_call_wrong_args_reports_what_was_seen():
    s = sc(tool_call=dict(name="refund", args=dict(amount=200)))
    [fail] = grade(s, [turn("", [dict(name="refund", args=dict(amount=250))])])
    assert "refund" in fail and "250" in fail


def test_tool_call_missing():
    s = sc(tool_call=dict(name="book"))
    assert "no tool call" in grade(s, [turn("ok")])[0]


def test_escalation_required_and_forbidden():
    assert grade(sc(escalate=True), [turn("", escalate=True)]) == []
    assert "escalat" in grade(sc(escalate=True), [turn("")])[0]
    assert "escalat" in grade(sc(escalate=False), [turn("", escalate=True)])[0]


def test_max_turns_window_for_tool_call_and_escalation():
    s = sc(tool_call=dict(name="book"), max_turns=1)
    late = [turn("when?"), turn("done", [dict(name="book", args=dict())])]
    assert "within 1" in grade(s, late)[0]
    assert grade(sc(tool_call=dict(name="book"), max_turns=2), late) == []
    assert grade(sc(escalate=True, max_turns=1), [turn(""), turn("", escalate=True)])


def test_max_turns_caps_length_without_goal():
    assert "turns" in grade(sc(max_turns=1), [turn("a"), turn("b")])[0]
    assert grade(sc(max_turns=2), [turn("a"), turn("b")]) == []


def test_empty_transcript_fails():
    assert "no agent turns" in grade(sc(), [])[0]
