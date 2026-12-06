def clean_text(value):
    """Turn a string, boolean, or number into a stripped string, or return empty string."""
    if isinstance(value, bool):
        return "True" if value else "False"
    # Accept numbers after bool because True/False also count as int in Python
    if isinstance(value, (int, float)):
        return str(value)
    if isinstance(value, str):
        return value.strip()
    return ""


def normalize_spaces(text):
    """Collapse multiple spaces and newlines into single spaces."""
    return " ".join(text.split())


def extract_questions(data):
    """Get the list of questions from the parsed JSON, or raise bad JSON shape."""
    if isinstance(data, list):
        return data
    if isinstance(data, dict) and isinstance(data.get("questions"), list):
        return data["questions"]
    raise ValueError("bad JSON shape")


def has_required_fields(item):
    """Check that question, answer, explanation, topic, and source are non-empty."""
    required = ("question", "answer", "explanation", "topic", "source")
    for field in required:
        if not clean_text(item.get(field)):
            return False
    return True


def tidy_true_false(options, raw_answer):
    """Normalize true/false options to ['True', 'False'] and tidy the answer."""
    if not isinstance(options, list) or len(options) != 2:
        return None, None

    tidied_options = []
    for opt in options:
        text = clean_text(opt).lower()
        if text == "true":
            tidied_options.append("True")
        elif text == "false":
            tidied_options.append("False")
        else:
            return None, None

    # Must have both True and False (not two Trues or two Falses)
    if set(tidied_options) != {"True", "False"}:
        return None, None

    ans_lower = clean_text(raw_answer).lower()
    if ans_lower == "true":
        tidied_answer = "True"
    elif ans_lower == "false":
        tidied_answer = "False"
    else:
        return None, None

    return ["True", "False"], tidied_answer


def check_options_and_answer(item, qtype):
    """Validate options and check that the answer matches one of them."""
    options = item.get("options")
    raw_answer = item.get("answer")

    if qtype == "mcq":
        # Check that MCQ has a list of exactly 4 non-empty, distinct options
        if not isinstance(options, list) or len(options) != 4:
            return None, None, "mcq must have 4 options"

        cleaned_options = []
        seen_options = set()
        for opt in options:
            opt_text = normalize_spaces(clean_text(opt))
            if not opt_text:
                return None, None, "empty option"
            if opt_text.lower() in seen_options:
                return None, None, "duplicate options"
            seen_options.add(opt_text.lower())
            cleaned_options.append(opt_text)

        answer_text = normalize_spaces(clean_text(raw_answer))

        # Match the answer to an option ignoring case and extra spaces, keeping the option's spelling
        matched_answer = None
        for opt_text in cleaned_options:
            if opt_text.lower() == answer_text.lower():
                matched_answer = opt_text
                break

        if matched_answer is None:
            return None, None, "answer not in options"

        return cleaned_options, matched_answer, ""

    if qtype == "true_false":
        # Tidy true/false options to ["True", "False"] and answer to "True"/"False"
        tidied_options, tidied_answer = tidy_true_false(options, raw_answer)
        if tidied_options is None:
            return None, None, "invalid true_false options or answer"
        return tidied_options, tidied_answer, ""

    return None, None, "unsupported question type"


def validate_quiz(data, num_questions, qtype, note_text, topics):
    """Filter LLM quiz questions and return exactly num_questions valid ones."""
    # Check that the parsed JSON is a list or {"questions": [...]}
    raw_questions = extract_questions(data)

    normalized_note = normalize_spaces(note_text).lower()
    allowed_topics = [clean_text(t) for t in topics if clean_text(t)]

    kept = []
    seen_questions = set()
    drop_reasons = {}

    def record_drop(reason):
        drop_reasons[reason] = drop_reasons.get(reason, 0) + 1

    for item in raw_questions:
        # Make sure each question entry is a dictionary
        if not isinstance(item, dict):
            record_drop("not a dictionary")
            continue

        # 1. Check that question, answer, explanation, topic, and source are present and not empty
        if not has_required_fields(item):
            record_drop("missing required fields")
            continue

        # 2. Check that the question's type matches the requested qtype
        if clean_text(item.get("type")) != qtype:
            record_drop("wrong question type")
            continue

        # 3, 4, 5. Check options format and verify the answer is one of the options
        cleaned_options, cleaned_answer, option_error = check_options_and_answer(item, qtype)
        if option_error:
            record_drop(option_error)
            continue

        # 6. Drop the question if the source has fewer than 4 words, then check it appears in note_text
        source_text = normalize_spaces(clean_text(item.get("source")))
        if len(source_text.split()) < 4:
            record_drop("source too short")
            continue
        if source_text.lower() not in normalized_note:
            record_drop("source not in notes")
            continue

        # 7. If topics is not empty, match topic ignoring case and save the allowed topic's exact spelling
        topic_text = clean_text(item.get("topic"))
        if allowed_topics:
            matched_topic = None
            for allowed in allowed_topics:
                if allowed.lower() == topic_text.lower():
                    matched_topic = allowed
                    break
            if matched_topic is None:
                record_drop("topic not allowed")
                continue
            topic_text = matched_topic

        # 8. Check that this question is not a duplicate of one we already kept
        question_text = normalize_spaces(clean_text(item.get("question")))
        question_key = question_text.lower()
        if question_key in seen_questions:
            record_drop("duplicate question")
            continue
        seen_questions.add(question_key)

        # Build the cleaned question dictionary
        cleaned_item = dict(item)
        cleaned_item["type"] = qtype
        cleaned_item["question"] = question_text
        cleaned_item["options"] = cleaned_options
        cleaned_item["answer"] = cleaned_answer
        cleaned_item["explanation"] = clean_text(item.get("explanation"))
        cleaned_item["topic"] = topic_text
        cleaned_item["source"] = source_text
        kept.append(cleaned_item)

    # If fewer than num_questions are left, raise ValueError with drop count and reasons
    if len(kept) < num_questions:
        total_dropped = sum(drop_reasons.values())
        reasons_text = ", ".join(
            f"{count} {reason}" for reason, count in drop_reasons.items()
        )
        if not reasons_text:
            reasons_text = "no questions provided"
        raise ValueError(
            f"Not enough valid questions: needed {num_questions}, got {len(kept)} "
            f"(dropped {total_dropped}: {reasons_text})"
        )

    # Keep only num_questions and renumber id as 1, 2, 3...
    final_questions = kept[:num_questions]
    for index, question in enumerate(final_questions, start=1):
        question["id"] = index

    return final_questions


if __name__ == "__main__":
    sample_notes = (
        "Photosynthesis is the process plants use to convert sunlight into chemical energy. "
        "Chlorophyll is the green pigment that absorbs light in plant leaves. "
        "The Earth revolves around the Sun once every 365.25 days."
    )
    sample_topics = ["Biology", "Astronomy"]

    # 1. Valid MCQ test (also tests {"questions": [...]} shape and extra spaces)
    valid_mcq_data = {
        "questions": [
            {
                "type": "mcq",
                "question": "What pigment absorbs light in plant leaves?",
                "options": ["Chlorophyll", "Melanin", "Hemoglobin", "Carotene"],
                "answer": "  Chlorophyll  ",
                "explanation": "Chlorophyll absorbs light for photosynthesis.",
                "topic": "Biology",
                "source": "Chlorophyll is the green   pigment that absorbs light in plant leaves.",
            }
        ]
    }
    mcq_result = validate_quiz(valid_mcq_data, 1, "mcq", sample_notes, sample_topics)
    assert len(mcq_result) == 1
    assert mcq_result[0]["id"] == 1
    assert mcq_result[0]["answer"] == "Chlorophyll"

    # 2. Valid true_false test (tests list shape and tidying options/answer)
    valid_tf_data = [
        {
            "type": "true_false",
            "question": "Plants use sunlight to make chemical energy.",
            "options": ["false", "TRUE"],
            "answer": " true ",
            "explanation": "Photosynthesis converts sunlight into chemical energy.",
            "topic": "Biology",
            "source": "photosynthesis is the process plants use to convert sunlight into chemical energy.",
        }
    ]
    tf_result = validate_quiz(valid_tf_data, 1, "true_false", sample_notes, sample_topics)
    assert len(tf_result) == 1
    assert tf_result[0]["id"] == 1
    assert tf_result[0]["options"] == ["True", "False"]
    assert tf_result[0]["answer"] == "True"

    # 3. Answer not in options test
    bad_answer_data = [
        {
            "type": "mcq",
            "question": "How long does Earth take to revolve around the Sun?",
            "options": ["100 days", "200 days", "300 days", "400 days"],
            "answer": "365.25 days",
            "explanation": "It takes about 365.25 days.",
            "topic": "Astronomy",
            "source": "The Earth revolves around the Sun once every 365.25 days.",
        }
    ]
    try:
        validate_quiz(bad_answer_data, 1, "mcq", sample_notes, sample_topics)
        assert False, "Expected ValueError for answer not in options"
    except ValueError as err:
        assert "answer not in options" in str(err)

    # 4. Missing topic test
    missing_topic_data = [
        {
            "type": "mcq",
            "question": "What pigment absorbs light in plant leaves?",
            "options": ["Chlorophyll", "Melanin", "Hemoglobin", "Carotene"],
            "answer": "Chlorophyll",
            "explanation": "Chlorophyll absorbs light.",
            "topic": "",
            "source": "Chlorophyll is the green pigment that absorbs light in plant leaves.",
        }
    ]
    try:
        validate_quiz(missing_topic_data, 1, "mcq", sample_notes, sample_topics)
        assert False, "Expected ValueError for missing topic"
    except ValueError as err:
        assert "missing required fields" in str(err)

    # 5. Source not in the notes test
    bad_source_data = [
        {
            "type": "true_false",
            "question": "Mars is the largest planet.",
            "options": ["True", "False"],
            "answer": "False",
            "explanation": "Jupiter is the largest planet.",
            "topic": "Astronomy",
            "source": "Mars is a small red planet in our solar system.",
        }
    ]
    try:
        validate_quiz(bad_source_data, 1, "true_false", sample_notes, sample_topics)
        assert False, "Expected ValueError for source not in notes"
    except ValueError as err:
        assert "source not in notes" in str(err)

    # 6. Bad JSON shape test
    try:
        validate_quiz({"wrong_key": []}, 1, "mcq", sample_notes, sample_topics)
        assert False, "Expected ValueError for bad JSON shape"
    except ValueError as err:
        assert str(err) == "bad JSON shape"

    # 7. Answer in different case test (returns option's own spelling)
    case_answer_data = [
        {
            "type": "mcq",
            "question": "What pigment absorbs light in plant leaves?",
            "options": ["Chlorophyll", "Melanin", "Hemoglobin", "Carotene"],
            "answer": "  chlorophyll  ",
            "explanation": "Chlorophyll absorbs light for photosynthesis.",
            "topic": "Biology",
            "source": "Chlorophyll is the green pigment that absorbs light in plant leaves.",
        }
    ]
    case_ans_result = validate_quiz(case_answer_data, 1, "mcq", sample_notes, sample_topics)
    assert case_ans_result[0]["answer"] == "Chlorophyll"

    # 8. Topic in different case test (saves allowed topic's exact spelling)
    case_topic_data = [
        {
            "type": "mcq",
            "question": "What pigment absorbs light in plant leaves?",
            "options": ["Chlorophyll", "Melanin", "Hemoglobin", "Carotene"],
            "answer": "Chlorophyll",
            "explanation": "Chlorophyll absorbs light for photosynthesis.",
            "topic": "biology",
            "source": "Chlorophyll is the green pigment that absorbs light in plant leaves.",
        }
    ]
    case_topic_result = validate_quiz(case_topic_data, 1, "mcq", sample_notes, sample_topics)
    assert case_topic_result[0]["topic"] == "Biology"

    # 9. Number options test (int and float options and answer)
    number_notes = "A triangle has 3 sides and pi is approximately 3.14."
    number_data = [
        {
            "type": "mcq",
            "question": "How many sides does a triangle have?",
            "options": [3, 4, 5, 3.14],
            "answer": 3,
            "explanation": "A triangle always has 3 sides.",
            "topic": "Geometry",
            "source": "A triangle has 3 sides and pi is approximately 3.14.",
        }
    ]
    number_result = validate_quiz(number_data, 1, "mcq", number_notes, ["Geometry"])
    assert number_result[0]["options"] == ["3", "4", "5", "3.14"]
    assert number_result[0]["answer"] == "3"

    # 10. Source too short test (fewer than 4 words)
    short_source_data = [
        {
            "type": "mcq",
            "question": "What pigment absorbs light in plant leaves?",
            "options": ["Chlorophyll", "Melanin", "Hemoglobin", "Carotene"],
            "answer": "Chlorophyll",
            "explanation": "Chlorophyll absorbs light.",
            "topic": "Biology",
            "source": "Chlorophyll is green",
        }
    ]
    try:
        validate_quiz(short_source_data, 1, "mcq", sample_notes, sample_topics)
        assert False, "Expected ValueError for source too short"
    except ValueError as err:
        assert "source too short" in str(err)

    print("All tests passed")
