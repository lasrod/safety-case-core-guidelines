# Assurance Forge integration example

An illustrative consumer integration of experimental SCCG retrieval, written for a tool like Assurance Forge. It is not Assurance Forge code; the graph format is a toy. See [docs/retrieval-release.md](../../../../docs/retrieval-release.md) for the release candidate it targets.

What the consumer owns, and where it is in [af_adapter.py](af_adapter.py):

| Concern | Function |
| --- | --- |
| Map the tool's element types onto SCCG element names | `SCCG_ELEMENT_BY_TOOL_TYPE` |
| Resolve the profile from the selected element | `catalog.resolve_profile(element=...)` in `review_element` |
| Build every package under its published field names, with availability by the published rule | `build_packages`, `availability` |
| Report packages it has no source for as `not_implemented`, and withheld ones as `withheld` | `IMPLEMENTED`, `withheld` |
| Keep retrieval opt-in and fall back to the existing workflow | `FEATURE_FLAG`, `run_review_with_fallback` |
| Present findings, coverage, and limitations, and persist them | not shown: the coverage record is the input |

Turning it on and off:

```bash
export SCCG_RETRIEVAL_EXPERIMENTAL=1   # retrieval with coverage completion, falling back to the published workflow
unset SCCG_RETRIEVAL_EXPERIMENTAL      # the published workflow, unchanged; no index is used
```

A review pins one `index_id` for all its calls: open one `RetrievalService` for the review, or one MCP server per work directory, and pass `provenance.index_id` from `sccg_get_review_profile` on every later call. Store the coverage record with the findings; it says which index and content version were used, which guidelines were assessed and how they were delivered, whether the fallback ran, and why a review was incomplete.

Running the example offline, with the scripted stand-in provider (no model, no cost), after loading the candidate bundle with `sccg-retrieval load <bundle> --promote` into the work directory:

```bash
cd integrations/retrieval
uv run python -c "
import json, os
from pathlib import Path
from sccg_retrieval.service import RetrievalService
from sccg_retrieval.paths import default_home
from sccg_retrieval.search import SearchConfig
from sccg_retrieval.evaluation.providers import ScriptedProvider
from sccg_retrieval.evaluation.review_eval import load_settings, load_pricing
import sys; sys.path.insert(0, 'examples/assurance_forge')
from af_adapter import review_element
os.environ['SCCG_RETRIEVAL_EXPERIMENTAL'] = '1'
service = RetrievalService.open(default_home(), config=SearchConfig.load('configs/search/lexical.json'))
graph = json.loads(Path('examples/assurance_forge/sample_graph.json').read_text())
result = review_element(graph, 'G2', service, ScriptedProvider(), load_settings(), load_pricing(), service.catalog)
print(result['execution'], result['coverage']['retrieval'])
"
```
