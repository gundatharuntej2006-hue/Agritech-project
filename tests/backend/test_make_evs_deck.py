"""EVS Review deck (B): source parsing and IEEE citation order. Layout is checked by rendering, not here."""
import pytest

pytest.importorskip("pptx")
import make_evs_deck as ev  # noqa: E402

MD = """<!-- note -->
Model version 3.0.0 | audit: 84 passed, 0 failed

# 1 Title
title: My Project
member: A | USN: 1
member: B | USN: 2
guide: Prof. G
guide_dept: Dept

# 3 Introduction
- **Domain:** yields [@5, @2]
  continued line
  - level two [@2]
Notes: say this

# 4 Literature Survey
| Approach | Gap |
| Old [@3] | noise |

# 7 Proposed Methodology
sub: Workflow
flow: Data :: crops [@5] -> Model :: forest [@19]
![Map](figures/out/fig5_map.png)

## Appendix - number trace (check row by row before submission)
| 1 | x |
"""


def test_parse_sections():
    s = ev.parse(MD)
    assert sorted(s) == [1, 3, 4, 7]
    assert s[1]["meta"]["member"] == ["A | USN: 1", "B | USN: 2"] and s[1]["meta"]["guide"] == ["Prof. G"]
    assert s[3]["bullets"] == [(0, "**Domain:** yields [@5, @2] continued line"), (1, "level two [@2]")]
    assert s[3]["notes"] == "say this"
    assert s[4]["table"] == [["Approach", "Gap"], ["Old [@3]", "noise"]]
    assert s[7]["sub"] == "Workflow" and s[7]["flow"] == [("Data", "crops [@5]"), ("Model", "forest [@19]")]
    assert s[7]["pics"][0][0] == "Map" and "number trace" not in str(s)


def test_citations_renumbered_in_order_of_first_use():
    s = ev.parse(MD)
    refs = ev.renumber(s)
    assert s[3]["bullets"][0][1].endswith("yields [1], [2] continued line")   # @5 -> 1, @2 -> 2, sorted
    assert s[3]["bullets"][1][1] == "level two [2]"
    assert s[4]["table"][1][0] == "Old [3]" and s[7]["flow"][1][1] == "forest [4]"
    assert refs == [ev.IEEE[5], ev.IEEE[2], ev.IEEE[3], ev.IEEE[19]]


def test_unknown_reference_and_demo_refused():
    with pytest.raises(SystemExit, match="no IEEE entry"):
        ev.renumber(ev.parse(MD.replace("[@3]", "[@99]")))
    with pytest.raises(SystemExit, match="demo"):
        ev.parse("> **DEMO LAYOUT PREVIEW - synthetic**\n" + MD)
