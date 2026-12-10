"""Green and red percentile labels on the player card and the Team tab."""
import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from data import percentile  # noqa: E402
from display import percentile_tier, rank_tier, tint  # noqa: E402

# A league where the stat runs evenly from 0 to 100, so a value is its own percentile.
REPORT = {"percentiles": {"pitchers": {"ERA": [i / 10 for i in range(101)]},
                          "hitters": {"wOBA": [0.2 + i / 1000 for i in range(101)]}}}


def test_only_the_top_and_bottom_quarters_get_a_tier():
    assert [percentile_tier(p) for p in (100, 75, 74, 50, 26, 25, 0)] == [
        "top", "top", None, None, None, "bottom", "bottom"]
    assert percentile_tier(None) is None
    assert percentile_tier(float("nan")) is None


def test_lower_is_better_stats_are_flipped_before_tiering():
    # A 1.00 ERA is near the bottom of the raw table, which makes it elite.
    assert percentile_tier(percentile(REPORT, "pitchers", "ERA", 1.0, high_is_good=False)) == "top"
    assert percentile_tier(percentile(REPORT, "pitchers", "ERA", 9.5, high_is_good=False)) == "bottom"
    # A higher-is-better stat keeps its direction.
    assert percentile_tier(percentile(REPORT, "hitters", "wOBA", 0.29, high_is_good=True)) == "top"
    assert percentile_tier(percentile(REPORT, "hitters", "wOBA", 0.21, high_is_good=True)) == "bottom"


def test_ten_teams_color_only_the_top_two_and_bottom_two():
    tiers = [rank_tier(r, 10) for r in range(1, 11)]
    assert tiers[:2] == ["top", "top"]
    assert tiers[2:8] == [None] * 6
    assert tiers[8:] == ["bottom", "bottom"]
    assert rank_tier(1, 3) is None   # too few to call a quarter


def test_tint_leaves_the_middle_plain():
    assert tint("91st percentile", "top") == ":green[91st percentile]"
    assert tint("3rd of 10", "bottom") == ":red[3rd of 10]"
    assert tint("50th percentile", None) == "50th percentile"


def test_percentile_table_keeps_qualified_players_and_names_their_quarters():
    import pandas as pd
    from data import percentile_table

    report = {"meta": {"hit_min_pa": 150, "pit_min_bf": 150},
              "percentiles": {"pitchers": {"ERA": [i / 10 for i in range(101)],
                                           "K%": [float(i) for i in range(101)]}}}
    pit = pd.DataFrame({"PLAYER": ["Ace", "Mid", "Rough", "Callup"],
                        "BF": [400, 300, 200, 40],
                        "ERA": [1.0, 5.0, 9.5, 0.0],
                        "K%": [90.0, 50.0, 10.0, 99.0]})
    table, left_out = percentile_table(pit, report, "pitcher")
    assert left_out == 1                                  # Callup is under 150 BF
    assert list(table["PLAYER"]) == ["Ace", "Mid", "Rough"]
    ace, mid, rough = (table.iloc[i] for i in range(3))
    assert ace["ERA"] >= 75 and ace["Top 25%"] == "ERA, K%"   # low ERA is flipped to good
    assert mid["Top 25%"] == "" and mid["Bottom 25%"] == ""
    assert rough["Bottom 25%"] == "ERA, K%"


def test_percentile_table_is_empty_without_a_report():
    import pandas as pd
    from data import percentile_table

    table, left_out = percentile_table(pd.DataFrame({"PLAYER": ["A"], "PA": [500]}), None, "hitter")
    assert table.empty and left_out == 0
