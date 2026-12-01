#!/usr/bin/env python3
"""BF-15: builds the "Zero Trust access" dashboard as OpenSearch Dashboards saved objects.

Output: bf15-dashboard.ndjson (next to this script). Import it in the Wazuh dashboard:
  menu -> Dashboards Management -> Saved objects -> Import -> select the file
  -> "Check for existing objects: automatically overwrite" -> Import.
If it asks for a missing index pattern, choose wazuh-alerts-*.

Why a script and not clicks: the dashboard is versioned in Git ("dashboards as code"), can be
re-created on a fresh Wazuh in one import, and every query is visible for review.

Data sources (all in the wazuh-alerts-* index, time field `timestamp`):
  100230  zt-sync: device compliant      -> #compliant added       = access GRANTED
  100231  zt-sync: device not compliant  -> #compliant removed     = access DENIED
  100232  zt-sync: error (fail-closed, nothing added)
  100400  zt-response: automatic revocation after a critical alert = access REVOKED
  100235  OPA decision log (every evaluation, compliant true/false)
All JSON values arrive as strings (Wazuh's JSON decoder), so they are keywords in the index:
latency is shown per revocation in a table, not averaged.
"""

import json
import os

INDEX = "wazuh-alerts-*"  # id of the index pattern the Wazuh app creates
PREFIX = "zt-bf15"

GRANTED = "rule.id:100230"
DENIED = "rule.id:100231"
REVOKED = "rule.id:100400"
FILTERS = [
    {"input": {"query": GRANTED, "language": "kuery"}, "label": "Granted"},
    {"input": {"query": DENIED, "language": "kuery"}, "label": "Denied"},
    {"input": {"query": REVOKED, "language": "kuery"}, "label": "Revoked"},
]
COLORS = {"Granted": "#54B399", "Denied": "#E7664C", "Revoked": "#AA6556"}


def search_source(query="", with_index=True):
    s = {"query": {"query": query, "language": "kuery"}, "filter": []}
    if with_index:
        s["indexRefName"] = "kibanaSavedObjectMeta.searchSourceJSON.index"
    return json.dumps(s)


INDEX_REF = [{"name": "kibanaSavedObjectMeta.searchSourceJSON.index", "type": "index-pattern", "id": INDEX}]


def vis(oid, title, vis_state, query="", ui_state=None, with_index=True, description=""):
    vis_state = dict(vis_state, title=title)
    return {
        "id": f"{PREFIX}-{oid}",
        "type": "visualization",
        "attributes": {
            "title": title,
            "description": description,
            "version": 1,
            "visState": json.dumps(vis_state),
            "uiStateJSON": json.dumps(ui_state or {}),
            "kibanaSavedObjectMeta": {"searchSourceJSON": search_source(query, with_index)},
        },
        "references": INDEX_REF if with_index else [],
        "migrationVersion": {"visualization": "7.10.0"},
    }


def saved_search(oid, title, query, columns, description=""):
    return {
        "id": f"{PREFIX}-{oid}",
        "type": "search",
        "attributes": {
            "title": title,
            "description": description,
            "hits": 0,
            "columns": columns,
            "sort": [["timestamp", "desc"]],
            "version": 1,
            "kibanaSavedObjectMeta": {"searchSourceJSON": search_source(query)},
        },
        "references": INDEX_REF,
        "migrationVersion": {"search": "7.9.3"},
    }


COUNT = {"id": "1", "enabled": True, "type": "count", "params": {}, "schema": "metric"}


def terms(agg_id, field, schema, size=10):
    return {"id": agg_id, "enabled": True, "type": "terms", "schema": schema,
            "params": {"field": field, "size": size, "order": "desc", "orderBy": "1",
                       "otherBucket": False, "missingBucket": False}}


# ----------------------------------------------------------------------------- panels

explain = vis("explain", "BF-15 - How to read this", {
    "type": "markdown", "aggs": [],
    "params": {"fontSize": 11, "openLinksInNewTab": False, "markdown": (
        "**Granted**: device posture OK, OPA says compliant, `#compliant` added to its Ziti "
        "identity (rule 100230).\n\n"
        "**Denied**: posture failed or stale, `#compliant` removed: the Ziti Dial policies refuse "
        "the apps (rule 100231).\n\n"
        "**Revoked**: critical alert (e.g. firewall off, 100210), the response engine cut access "
        "in seconds (rule 100400).\n\n"
        "Sources: `zt-sync` (every 30 s), `zt-response`, OPA decision logs (100235)."
    )},
}, with_index=False)

totals = vis("totals", "BF-15 - Granted / Denied / Revoked", {
    "type": "metric",
    "aggs": [COUNT, {"id": "2", "enabled": True, "type": "filters", "schema": "group",
                     "params": {"filters": FILTERS}}],
    "params": {"addTooltip": True, "addLegend": False, "type": "metric", "metric": {
        "percentageMode": False, "useRanges": False, "colorSchema": "Green to Red",
        "metricColorMode": "None", "colorsRange": [{"from": 0, "to": 10000}],
        "labels": {"show": True}, "invertColors": False,
        "style": {"bgFill": "#000", "bgColor": False, "labelColor": False, "subText": "", "fontSize": 48}}},
})

timeline = vis("timeline", "BF-15 - Access events over time", {
    "type": "histogram",
    "aggs": [
        COUNT,
        {"id": "2", "enabled": True, "type": "date_histogram", "schema": "segment",
         "params": {"field": "timestamp", "useNormalizedOpenSearchInterval": True, "interval": "auto",
                    "drop_partials": False, "min_doc_count": 1, "extended_bounds": {}}},
        {"id": "3", "enabled": True, "type": "filters", "schema": "group", "params": {"filters": FILTERS}},
    ],
    "params": {
        "type": "histogram", "grid": {"categoryLines": False},
        "categoryAxes": [{"id": "CategoryAxis-1", "type": "category", "position": "bottom", "show": True,
                          "style": {}, "scale": {"type": "linear"},
                          "labels": {"show": True, "filter": True, "truncate": 100}, "title": {}}],
        "valueAxes": [{"id": "ValueAxis-1", "name": "LeftAxis-1", "type": "value", "position": "left",
                       "show": True, "style": {}, "scale": {"type": "linear", "mode": "normal"},
                       "labels": {"show": True, "rotate": 0, "filter": False, "truncate": 100},
                       "title": {"text": "Events"}}],
        "seriesParams": [{"show": True, "type": "histogram", "mode": "stacked",
                          "data": {"label": "Count", "id": "1"}, "valueAxis": "ValueAxis-1",
                          "drawLinesBetweenPoints": True, "lineWidth": 2, "showCircles": True}],
        "addTooltip": True, "addLegend": True, "legendPosition": "right", "times": [],
        "addTimeMarker": False, "labels": {"show": False},
        "thresholdLine": {"show": False, "value": 10, "width": 1, "style": "full", "color": "#E7664C"},
    },
}, ui_state={"vis": {"colors": COLORS}})

opa = vis("opa", "BF-10 - OPA decisions (compliant?)", {
    "type": "pie",
    "aggs": [COUNT, terms("2", "data.result.compliant", "segment", 5)],
    "params": {"type": "pie", "addTooltip": True, "addLegend": True, "legendPosition": "right",
               "isDonut": True, "labels": {"show": True, "values": True, "last_level": True, "truncate": 100}},
}, query="rule.id:100235", ui_state={"vis": {"colors": {"true": "#54B399", "false": "#E7664C"}}})

reasons = vis("reasons", "BF-15 - Why access was denied", {
    "type": "table",
    "aggs": [COUNT, terms("2", "data.reasons", "bucket", 10)],
    "params": {"perPage": 10, "showPartialRows": False, "showMetricsAtAllLevels": False,
               "sort": {"columnIndex": None, "direction": None}, "showTotal": False,
               "totalFunc": "sum", "percentageCol": ""},
}, query=DENIED)

revocations = saved_search(
    "revocations", "BF-13/15 - Revocations (latency in seconds)", REVOKED,
    ["data.target_user", "data.agent", "data.rule_description", "data.latency_s",
     "data.actions.keycloak_logout", "data.actions.notify"])

access_log = saved_search(
    "access-log", "BF-15 - Access decisions log", "rule.id:(100230 or 100231 or 100232)",
    ["rule.id", "data.agent", "data.target_user", "data.event", "data.change", "data.reasons", "data.error"])

# (object, x, y, w, h) on the 48-column grid
LAYOUT = [
    (explain, 0, 0, 16, 9), (totals, 16, 0, 32, 9),
    (timeline, 0, 9, 32, 14), (opa, 32, 9, 16, 14),
    (revocations, 0, 23, 48, 12),
    (access_log, 0, 35, 32, 15), (reasons, 32, 35, 16, 15),
]

panels, refs = [], []
for i, (obj, x, y, w, h) in enumerate(LAYOUT):
    panels.append({"version": "7.10.2", "gridData": {"x": x, "y": y, "w": w, "h": h, "i": str(i + 1)},
                   "panelIndex": str(i + 1), "embeddableConfig": {}, "panelRefName": f"panel_{i}"})
    refs.append({"name": f"panel_{i}", "type": obj["type"], "id": obj["id"]})

dashboard = {
    "id": f"{PREFIX}-dashboard",
    "type": "dashboard",
    "attributes": {
        "title": "BF-15 Zero Trust access",
        "description": "Accesses granted, denied and revoked (zt-sync, response engine, OPA).",
        "hits": 0,
        "panelsJSON": json.dumps(panels),
        "optionsJSON": json.dumps({"hidePanelTitles": False, "useMargins": True}),
        "version": 1,
        "timeRestore": True, "timeFrom": "now-7d", "timeTo": "now",
        "refreshInterval": {"pause": False, "value": 30000},
        "kibanaSavedObjectMeta": {"searchSourceJSON": search_source(with_index=False)},
    },
    "references": refs,
    "migrationVersion": {"dashboard": "7.9.3"},
}

if __name__ == "__main__":
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "bf15-dashboard.ndjson")
    objs = [o for o, *_ in LAYOUT] + [dashboard]
    with open(out, "w", encoding="utf-8", newline="\n") as f:
        for o in objs:
            f.write(json.dumps(o, separators=(",", ":")) + "\n")
    print(f"wrote {len(objs)} saved objects to {out}")
