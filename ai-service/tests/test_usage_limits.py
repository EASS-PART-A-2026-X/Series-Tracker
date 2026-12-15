import pytest
from pydantic_ai import UsageLimitExceeded
from pydantic_ai.usage import RequestUsage, RunUsage, UsageLimits


def test_next_step_is_blocked_at_the_request_limit():
    limits = UsageLimits(request_limit=5)
    limits.check_before_request(RunUsage(requests=4))
    with pytest.raises(UsageLimitExceeded):
        limits.check_before_request(RunUsage(requests=5))


def test_a_reported_response_can_cross_the_token_threshold():
    limits = UsageLimits(total_tokens_limit=20_000)
    usage = RunUsage(requests=1, input_tokens=18_000, output_tokens=500)
    limits.check_before_request(usage)
    usage.incr(RequestUsage(input_tokens=2_000, output_tokens=1_000))
    assert usage.total_tokens == 21_500
    with pytest.raises(UsageLimitExceeded):
        limits.check_tokens(usage)
