import asyncio
from types import SimpleNamespace


def test_fake_model_adapter_uses_closed_script_without_network(monkeypatch) -> None:
    import socket

    from app.modules.evaluation.fake_model import FakeModelAdapter

    monkeypatch.setattr(
        socket,
        "create_connection",
        lambda *args, **kwargs: (_ for _ in ()).throw(
            AssertionError("network transport constructed")
        ),
    )
    adapter = FakeModelAdapter(
        {
            "fixed-purpose": {
                "option_id": "option-1",
            }
        }
    )
    response = asyncio.run(
        adapter.complete(
            SimpleNamespace(
                purpose="fixed-purpose",
                prompt_version="evaluation-fake-v1",
            )
        )
    )

    assert response.json_payload == {"option_id": "option-1"}
    assert response.configured_model == "evaluation-fake"
    assert response.actual_model_version == "evaluation-fake-v1"
    assert response.input_tokens == response.output_tokens == response.elapsed_ms == 0
    assert adapter.call_count == 1
    assert adapter.estimated_external_cost_cents == 0
    assert adapter.actual_external_cost_cents == 0
