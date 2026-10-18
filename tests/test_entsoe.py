"""Offline tests for src/data/entsoe.py — no network, no token.

The XML fixtures are handwritten in the Transparency Platform's document
shape (namespace, TimeSeries > Period > Point), so the parser is pinned to
the real format without recording a response that would carry a token.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest
import requests

from src.data.entsoe import (
    AMPRION,
    DE_AT_LU,
    DE_LU,
    EntsoeFetchError,
    EntsoeLoader,
    parse_timeseries,
    redact,
    utc_to_local_hourly,
)

NS = "urn:iec62325.351:tc57wg16:451-6:generationloaddocument:3:0"
FAKE_TOKEN = "12345678-abcd-4ef0-9876-0123456789ab"


def _doc(series: list[tuple[str | None, str, str, str, list[tuple[int, float]]]],
         curve: str = "A01", qty_tag: str = "quantity") -> str:
    """series: (psrType, resolution, start, end, [(position, value), ...])."""
    parts = [f'<?xml version="1.0" encoding="UTF-8"?><GL_MarketDocument xmlns="{NS}">']
    for psr, res, start, end, points in series:
        psr_xml = f"<MktPSRType><psrType>{psr}</psrType></MktPSRType>" if psr else ""
        pts = "".join(
            f"<Point><position>{p}</position><{qty_tag}>{v}</{qty_tag}></Point>" for p, v in points
        )
        parts.append(
            f"<TimeSeries><curveType>{curve}</curveType>{psr_xml}<Period>"
            f"<timeInterval><start>{start}</start><end>{end}</end></timeInterval>"
            f"<resolution>{res}</resolution>{pts}</Period></TimeSeries>"
        )
    parts.append("</GL_MarketDocument>")
    return "".join(parts)


ACK = (
    '<?xml version="1.0" encoding="UTF-8"?>'
    '<Acknowledgement_MarketDocument xmlns="urn:iec62325.351:tc57wg16:451-1:acknowledgementdocument:7:0">'
    "<Reason><code>999</code><text>No matching data found for Data item ...</text></Reason>"
    "</Acknowledgement_MarketDocument>"
)


# -- parsing ---------------------------------------------------------------
def test_parse_basic_pt15m():
    xml = _doc([(None, "PT15M", "2026-01-05T00:00Z", "2026-01-05T01:00Z",
                 [(1, 10.0), (2, 20.0), (3, 30.0), (4, 40.0)])])
    long = parse_timeseries(xml)
    assert list(long["value"]) == [10.0, 20.0, 30.0, 40.0]
    assert long["timestamp"].iloc[1] == pd.Timestamp("2026-01-05T00:15Z")
    assert set(long["res_minutes"]) == {15}


def test_parse_a03_forward_fills_skipped_positions():
    # A03 "variable sized block": position 2 and 3 omitted = repeat position 1
    xml = _doc([(None, "PT15M", "2026-01-05T00:00Z", "2026-01-05T01:00Z",
                 [(1, 10.0), (4, 40.0)])], curve="A03", qty_tag="price.amount")
    long = parse_timeseries(xml)
    assert list(long["value"]) == [10.0, 10.0, 10.0, 40.0]


def test_parse_keeps_psr_types_apart():
    xml = _doc([
        ("B16", "PT60M", "2026-01-05T00:00Z", "2026-01-05T02:00Z", [(1, 1.0), (2, 2.0)]),
        ("B19", "PT60M", "2026-01-05T00:00Z", "2026-01-05T02:00Z", [(1, 5.0), (2, 6.0)]),
    ])
    long = parse_timeseries(xml)
    assert sorted(long["psr"].unique()) == ["B16", "B19"]
    assert long.loc[long.psr == "B19", "value"].tolist() == [5.0, 6.0]


def test_no_matching_data_is_empty_not_error():
    long = parse_timeseries(ACK)
    assert long.empty
    assert list(long.columns) == ["psr", "res_minutes", "timestamp", "value"]


def test_other_acknowledgement_raises():
    bad = ACK.replace("No matching data found", "Authentication failed")
    with pytest.raises(EntsoeFetchError):
        parse_timeseries(bad)


# -- UTC -> local hourly -----------------------------------------------------
def _long_from(index_utc: pd.DatetimeIndex, values, res=60) -> pd.DataFrame:
    return pd.DataFrame({"psr": "-", "res_minutes": res, "timestamp": index_utc,
                         "value": np.asarray(values, dtype=float)})


def test_quarter_hours_average_and_incomplete_hour_is_nan():
    idx = pd.date_range("2026-01-05 23:00", periods=8, freq="15min", tz="UTC")  # 00:00-02:00 Berlin
    vals = [1, 2, 3, 4, 10, 20, 30, 40]
    long = _long_from(idx, vals, res=15).drop(index=6)  # one quarter-hour missing in hour 2
    s = utc_to_local_hourly(long, fill="interpolate")
    assert s.loc["2026-01-06 00:00"] == pytest.approx(2.5)
    assert np.isnan(s.loc["2026-01-06 01:00"])


def test_spring_dst_day_has_24_hours_interpolated():
    # 2015-03-29: local 02:00 does not exist
    idx = pd.date_range("2015-03-28 23:00", "2015-03-29 21:00", freq="h", tz="UTC")
    long = _long_from(idx, np.arange(len(idx)) * 1.0)
    s = utc_to_local_hourly(long, fill="interpolate")
    day = s.loc["2015-03-29"]
    assert len(day) == 24
    assert day.loc["2015-03-29 02:00"] == pytest.approx((day.loc["2015-03-29 01:00"] + day.loc["2015-03-29 03:00"]) / 2)


def test_spring_dst_ffill_mode_repeats_previous_hour():
    idx = pd.date_range("2015-03-28 23:00", "2015-03-29 21:00", freq="h", tz="UTC")
    long = _long_from(idx, np.arange(len(idx)) * 1.0)
    s = utc_to_local_hourly(long, fill="ffill")
    assert s.loc["2015-03-29 02:00"] == s.loc["2015-03-29 01:00"]


def test_autumn_dst_day_collapses_to_24_by_mean():
    # 2015-10-25: local 02:00 occurs twice (00:00Z and 01:00Z)
    idx = pd.date_range("2015-10-24 22:00", "2015-10-25 22:00", freq="h", tz="UTC")
    vals = np.arange(len(idx)) * 1.0
    s = utc_to_local_hourly(_long_from(idx, vals), fill="interpolate")
    day = s.loc["2015-10-25"]
    assert len(day) == 24
    assert day.loc["2015-10-25 02:00"] == pytest.approx((vals[2] + vals[3]) / 2)


def test_non_dst_gap_stays_nan():
    idx = pd.date_range("2026-01-05 23:00", periods=24, freq="h", tz="UTC").delete(5)
    s = utc_to_local_hourly(_long_from(idx, np.ones(23)), fill="interpolate")
    assert s.isna().sum() == 1


# -- redaction -----------------------------------------------------------------
def test_redact_scrubs_uuid_and_explicit_token():
    msg = f"https://x/api?securityToken={FAKE_TOKEN}&a=1"
    assert FAKE_TOKEN not in redact(msg)
    assert "secret-abc" not in redact("t=secret-abc", token="secret-abc")


class _ExplodingClient:
    configured = True
    _token = FAKE_TOKEN

    def query(self, params):
        raise requests.ConnectionError(
            f"Max retries exceeded with url: /api?securityToken={FAKE_TOKEN}"
        )


def test_network_error_is_redacted_and_not_chained():
    loader = EntsoeLoader(client=_ExplodingClient())
    with pytest.raises(EntsoeFetchError) as info:
        loader.fetch_load_forecast("2026-01-05", "2026-01-06")
    assert FAKE_TOKEN not in str(info.value)
    # `from None`: the original exception (whose text holds the URL) must
    # not ride along as __cause__/__context__ into a printed traceback.
    assert info.value.__cause__ is None
    assert info.value.__suppress_context__ is True


# -- loader assembly ---------------------------------------------------------------
class _FakeClient:
    """Serves one synthetic day per documentType, recording requested domains."""

    configured = True
    _token = FAKE_TOKEN

    def __init__(self):
        self.calls = []

    def query(self, params):
        self.calls.append(params)
        start = "2026-01-04T23:00Z"
        end = "2026-01-05T23:00Z"
        pts = [(i + 1, float(i)) for i in range(24)]
        doc = params["documentType"]
        if doc == "A44":
            return _doc([(None, "PT60M", start, end, pts)], qty_tag="price.amount")
        if doc == "A65":
            return _doc([(None, "PT60M", start, end, [(p, v + 100) for p, v in pts])])
        if doc == "A69":
            return _doc([
                ("B16", "PT60M", start, end, pts),
                ("B18", "PT60M", start, end, pts),
                ("B19", "PT60M", start, end, pts),
            ])
        raise AssertionError(doc)


def test_fetch_exog_schema_and_domains():
    client = _FakeClient()
    df = EntsoeLoader(client=client).fetch_exog("2026-01-05", "2026-01-05")
    assert list(df.columns) == ["price", "exog_1", "exog_2"]
    assert len(df) == 24 and df.index.tz is None
    assert df["exog_2"].iloc[3] == pytest.approx(9.0)  # 3 psr x 3.0
    assert df["exog_1"].iloc[0] == pytest.approx(100.0)
    a65 = [c for c in client.calls if c["documentType"] == "A65"][0]
    assert a65["outBiddingZone_Domain"] == AMPRION
    a44 = [c for c in client.calls if c["documentType"] == "A44"][0]
    assert a44["in_Domain"] == DE_LU


def test_price_domain_switches_at_bidding_zone_split():
    client = _FakeClient()
    loader = EntsoeLoader(client=client)
    loader.fetch_prices("2018-09-29", "2018-10-02")
    domains = {c["in_Domain"] for c in client.calls}
    assert domains == {DE_AT_LU, DE_LU}


def test_error_message_drops_request_url():
    class _HttpErrClient:
        _token = FAKE_TOKEN

        def query(self, params):
            raise requests.HTTPError(f"599 Server Error: status code 599 for url: https://x/api?a=1&securityToken={FAKE_TOKEN}")

    with pytest.raises(EntsoeFetchError) as info:
        EntsoeLoader(client=_HttpErrClient()).fetch_load_forecast("2026-01-05", "2026-01-06")
    assert "for url" not in str(info.value) and "https://" not in str(info.value)
    assert "599 Server Error" in str(info.value)


def test_actuals_use_realized_process_type():
    class _C(_FakeClient):
        def query(self, params):
            self.calls.append(params)
            pts = [(i + 1, float(i)) for i in range(24)]
            return _doc([(params.get("psrType"), "PT60M", "2026-01-04T23:00Z", "2026-01-05T23:00Z", pts)])

    c = _C()
    L = EntsoeLoader(client=c)
    L.fetch_load_actual("2026-01-05", "2026-01-05")
    s = L.fetch_wind_solar_actual("2026-01-05", "2026-01-05")
    assert {k["processType"] for k in c.calls} == {"A16"}
    assert {k["psrType"] for k in c.calls if k["documentType"] == "A75"} == {"B16", "B18", "B19"}
    assert s.iloc[3] == pytest.approx(9.0)


def _a75(order: str) -> str:
    """A75 shape: generation (inBiddingZone) + a consumption (outBiddingZone) A03 single zero point."""
    gen = (f"<TimeSeries><inBiddingZone_Domain.mRID>{DE_LU}</inBiddingZone_Domain.mRID><curveType>A03</curveType>"
           "<MktPSRType><psrType>B19</psrType></MktPSRType><Period><timeInterval><start>2023-06-04T22:00Z</start>"
           "<end>2023-06-04T23:00Z</end></timeInterval><resolution>PT15M</resolution>"
           + "".join(f"<Point><position>{i}</position><quantity>{100 * i}</quantity></Point>" for i in range(1, 5))
           + "</Period></TimeSeries>")
    con = (f"<TimeSeries><outBiddingZone_Domain.mRID>{DE_LU}</outBiddingZone_Domain.mRID><curveType>A03</curveType>"
           "<MktPSRType><psrType>B19</psrType></MktPSRType><Period><timeInterval><start>2023-06-04T22:00Z</start>"
           "<end>2023-06-04T23:00Z</end></timeInterval><resolution>PT15M</resolution>"
           "<Point><position>1</position><quantity>0</quantity></Point></Period></TimeSeries>")
    body = con + gen if order == "consumption_first" else gen + con
    return f'<?xml version="1.0" encoding="UTF-8"?><GL_MarketDocument xmlns="{NS}">{body}</GL_MarketDocument>'


@pytest.mark.parametrize("order", ["consumption_first", "generation_first"])
def test_a75_consumption_series_is_dropped_regardless_of_order(order):
    long = parse_timeseries(_a75(order), generation_only=True)
    assert long["value"].tolist() == [100.0, 200.0, 300.0, 400.0]
    s = utc_to_local_hourly(long, fill="interpolate")
    assert s.iloc[0] == pytest.approx(250.0)


def test_a75_bug_reproduces_without_the_filter():
    # the defect: consumption zeros listed first win the dedupe
    s = utc_to_local_hourly(parse_timeseries(_a75("consumption_first")), fill="interpolate")
    assert s.iloc[0] == pytest.approx(0.0)


def _a44(order: str, seqs=(1, 2)) -> str:
    """A44 shape since 2025: one TimeSeries per classification sequence, same day and resolution.
    Sequence 1 is the SDAC day-ahead price (matches Energy-Charts/SMARD exactly); sequence 2 is
    another price, published earlier and listed FIRST by the API (logs/decisions.md 2026-10-17 c)."""
    def ts(seq, base):
        s = "" if seq is None else (f"<classificationSequence_AttributeInstanceComponent.position>{seq}"
                                    "</classificationSequence_AttributeInstanceComponent.position>")
        return (f"<TimeSeries><auction.type>A01</auction.type><contract_MarketAgreement.type>A01"
                f"</contract_MarketAgreement.type>{s}<curveType>A03</curveType><Period><timeInterval>"
                "<start>2026-10-16T22:00Z</start><end>2026-10-16T23:00Z</end></timeInterval><resolution>PT15M</resolution>"
                + "".join(f"<Point><position>{i}</position><price.amount>{base + i}</price.amount></Point>" for i in range(1, 5))
                + "</Period></TimeSeries>")
    parts = [ts(q, 100.0 if q == 1 else 200.0) for q in seqs]
    body = "".join(reversed(parts)) if order == "seq2_first" else "".join(parts)
    return f'<?xml version="1.0" encoding="UTF-8"?><Publication_MarketDocument xmlns="{NS}">{body}</Publication_MarketDocument>'


@pytest.mark.parametrize("order", ["seq2_first", "seq1_first"])
def test_a44_keeps_classification_sequence_1_regardless_of_order(order):
    long = parse_timeseries(_a44(order), price_sequence=1)
    assert long["value"].tolist() == [101.0, 102.0, 103.0, 104.0]


def test_a44_bug_reproduces_without_the_filter():
    # the defect: sequence 2 is listed first and wins the dedupe
    s = utc_to_local_hourly(parse_timeseries(_a44("seq2_first")), fill="interpolate")
    assert s.iloc[0] == pytest.approx(202.5)


def test_a44_only_sequence_2_published_means_no_price_yet():
    # before the SDAC auction only sequence 2 exists: that day must stay NaN, not borrow it
    assert parse_timeseries(_a44("seq1_first", seqs=(2,)), price_sequence=1).empty


def test_a44_without_a_sequence_element_is_kept():
    # older documents carry a single unlabelled series
    assert len(parse_timeseries(_a44("seq1_first", seqs=(None,)), price_sequence=1)) == 4


def test_fetch_prices_requests_sequence_1():
    class _C:
        configured = True
        _token = FAKE_TOKEN

        def query(self, params):
            return _a44("seq2_first")

    s = EntsoeLoader(client=_C()).fetch_prices("2026-10-17", "2026-10-17")
    assert s.loc["2026-10-17 00:00"] == pytest.approx(102.5)


def test_dedupe_finest_resolution_is_per_hour_not_per_span():
    # sequence 1 (SDAC) was PT60M until 2025-09-30 and PT15M after: a span-wide
    # "finest wins" dropped every hourly value before the switch (2026-10-17 c)
    hourly = _a44_res("PT60M", "2025-09-30T21:00Z", "2025-09-30T22:00Z", [(1, 50.0)])
    quarter = _a44_res("PT15M", "2025-09-30T22:00Z", "2025-09-30T23:00Z", [(1, 10.0), (2, 20.0), (3, 30.0), (4, 40.0)])
    long = pd.concat([parse_timeseries(hourly, price_sequence=1), parse_timeseries(quarter, price_sequence=1)])
    s = utc_to_local_hourly(long, fill="interpolate")
    assert s.loc["2025-09-30 23:00"] == pytest.approx(50.0)
    assert s.loc["2025-10-01 00:00"] == pytest.approx(25.0)


def _a44_res(res, start, end, points):
    pts = "".join(f"<Point><position>{p}</position><price.amount>{v}</price.amount></Point>" for p, v in points)
    return (f'<?xml version="1.0" encoding="UTF-8"?><Publication_MarketDocument xmlns="{NS}"><TimeSeries>'
            "<classificationSequence_AttributeInstanceComponent.position>1</classificationSequence_AttributeInstanceComponent.position>"
            f"<curveType>A03</curveType><Period><timeInterval><start>{start}</start><end>{end}</end></timeInterval>"
            f"<resolution>{res}</resolution>{pts}</Period></TimeSeries></Publication_MarketDocument>")
