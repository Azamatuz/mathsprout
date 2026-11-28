"""The Problem value object produced by every generator."""
from __future__ import annotations

import json
from dataclasses import dataclass


@dataclass
class Problem:
    prompt: str                    # plain text, printable: "47 + 38 = ?", "3/8 ○ 5/8"
    answer: str                    # canonical answer: "85", "<", "3:25", "$1.04", "12 R 3"
    parts: dict | None = None      # structured data the UI uses to draw the problem
    # Filled in from the skill by the worksheet builder, unless the generator
    # sets them (mixed-review skills draw problems with different answer types).
    answer_type: str | None = None
    layout: str | None = None

    def dedupe_key(self) -> str:
        """Two problems are duplicates when prompt and drawing data match."""
        return self.prompt + "|" + json.dumps(self.parts, sort_keys=True)

    def public_dict(self, index: int) -> dict:
        """What the browser may see before submission: never the answer."""
        return {
            "index": index,
            "prompt": self.prompt,
            "parts": self.parts,
            "answer_type": self.answer_type,
            "layout": self.layout,
        }
