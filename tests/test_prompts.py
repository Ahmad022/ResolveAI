
import pytest

from prompts import (
    build_system_prompt,
    PROMPT_VERSION,
    SECURITY_RULES,
    READ_ONLY_RULES
)


def test_prompt_version():

    assert PROMPT_VERSION == "2.0.0"


def test_prompt_identity():

    prompt = build_system_prompt()

    assert "ResolveAI" in prompt


def test_read_only_constraints():

    for style in [
        "concise",
        "balanced",
        "detailed"
    ]:

        prompt = build_system_prompt(
            response_style=style
        )

        assert READ_ONLY_RULES in prompt


def test_security_constraints():

    for count in range(5):

        prompt = build_system_prompt(
            observation_count=count
        )

        assert SECURITY_RULES in prompt


def test_initial_context():

    prompt = build_system_prompt(
        observation_count=0
    )

    assert "no tool observations yet" in prompt


def test_observation_context():

    prompt = build_system_prompt(
        observation_count=3
    )

    assert "3 tool observations" in prompt


def test_response_styles():

    concise = build_system_prompt(
        response_style="concise"
    )

    detailed = build_system_prompt(
        response_style="detailed"
    )

    assert concise != detailed

    assert "Respond briefly" in concise

    assert "structured explanation" in detailed


def test_invalid_response_style():

    with pytest.raises(ValueError):

        build_system_prompt(
            response_style="invalid"
        )


def test_invalid_observation_count():

    with pytest.raises(ValueError):

        build_system_prompt(
            observation_count=-1
        )
