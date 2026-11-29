"""The versions this package publishes, each for a different contract.

| Constant | Covers |
| --- | --- |
| RETRIEVAL_CONTRACT_VERSION | Tool requests and responses, and the coverage record |
| INDEX_FORMAT_VERSION | Prepared index directory, bundle layout, and index manifest |
| EVAL_FORMAT_VERSION | Evaluation cases and run records |
| SUPPORTED_RETRIEVAL_FORMAT_VERSIONS | The dist/retrieval_manifest.json `retrieval.format_version` values this package can read |

The chunking policies carry their own versions in chunking.py.
"""
from __future__ import annotations

# 0.x: experimental; a minor may change the response shape.
RETRIEVAL_CONTRACT_VERSION = "0.1.0"
INDEX_FORMAT_VERSION = "1.0.0"
EVAL_FORMAT_VERSION = "1.0.0"
SUPPORTED_RETRIEVAL_FORMAT_VERSIONS = ("1.0.0",)
# The dist/ contract majors whose catalogues this package understands.
SUPPORTED_SCHEMA_MAJORS = ("3",)
