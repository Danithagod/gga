"""Unit tests for the JSON-to-Terse-DSL S1 dataset converter."""

from __future__ import annotations

import json
from pathlib import Path

from architectures.arch2_split_reflex_planner.vlm_client import (
    SYSTEM1_DSL_SYSTEM_PROMPT,
    parse_terse_dsl,
)
from scripts.convert_dataset_to_dsl import convert_jsonl, json_s1_to_dsl


def test_json_s1_to_dsl_click_drag_and_seq_roundtrip() -> None:
    click_dsl = json_s1_to_dsl(
        {
            "thought": "Click start button",
            "target_xy": [500, 620],
            "steps": [
                {"buttons": ["left"], "x": 500, "y": 620, "duration_ms": 100},
                {"x": 500, "y": 620, "duration_ms": 100},
            ],
        }
    )
    assert click_dsl == "click 500 620"
    steps, txy, _ = parse_terse_dsl(click_dsl, viewport=(1600, 1000), horizon_steps=5)
    assert len(steps) == 2
    assert steps[0]["buttons"] == ["left"]
    assert steps[1].get("buttons", []) == []
    assert txy == (0.5, 0.62)

    drag_dsl = json_s1_to_dsl(
        {
            "steps": [
                {"buttons": ["left"], "x": 100, "y": 200, "duration_ms": 150},
                {"buttons": ["left"], "x": 700, "y": 500, "duration_ms": 200},
            ]
        }
    )
    assert drag_dsl == "drag 100 200 700 500"
    dsteps, _, _ = parse_terse_dsl(drag_dsl, viewport=(1600, 1000), horizon_steps=5)
    assert len(dsteps) == 3

    seq_dsl = json_s1_to_dsl(
        {
            "steps": [
                {"keys": ["ArrowRight", "Space"], "duration_ms": 200},
                {"keys": ["d"], "buttons": ["left"], "x": 720, "y": 310, "duration_ms": 200},
            ]
        }
    )
    assert seq_dsl == "seq 200 ArrowRight+Space; 200 d click 720 310"
    ssteps, _, _ = parse_terse_dsl(seq_dsl, viewport=(1600, 1000), horizon_steps=5)
    assert len(ssteps) == 2
    assert ssteps[0]["keys"] == ["ArrowRight", "Space"]
    assert ssteps[1]["buttons"] == ["left"]


def test_convert_jsonl_filters_s2_and_rewrites_prompt(tmp_path: Path) -> None:
    inp = tmp_path / "in.jsonl"
    out = tmp_path / "out.jsonl"
    rows = [
        {
            "messages": [
                {"role": "system", "content": "You are an expert Generalist Gaming Agent"},
                {
                    "role": "user",
                    "content": [
                        {"type": "image", "image": "data:image/jpeg;base64,AAA"},
                        {"type": "text", "text": "Viewport: 1600x1000\nRespond with compact JSON: `thought`..."},
                    ],
                },
                {
                    "role": "assistant",
                    "content": json.dumps({"thought": "fire", "steps": [{"keys": ["Space"], "duration_ms": 200}]}),
                },
            ]
        },
        {
            "messages": [
                {"role": "system", "content": "You are System 2 strategic coach"},
                {"role": "user", "content": "update"},
                {"role": "assistant", "content": json.dumps({"goal": "x", "subgoal_hierarchy": ["a"]})},
            ]
        },
    ]
    inp.write_text("\n".join(json.dumps(r) for r in rows) + "\n", encoding="utf-8")
    stats = convert_jsonl(inp, out)
    assert stats["s1_dsl_out"] == 1
    assert stats["s2_skipped"] == 1
    assert stats["parse_skipped"] == 0

    written = [json.loads(ln) for ln in out.read_text(encoding="utf-8").splitlines()]
    assert len(written) == 1
    assert written[0]["messages"][0]["content"] == SYSTEM1_DSL_SYSTEM_PROMPT
    assert written[0]["messages"][2]["content"] == "seq 200 Space"
    assert "terse DSL" in written[0]["messages"][1]["content"][1]["text"]
