#!/usr/bin/env python3
import argparse
import json
import os
import sys
import math
import statistics
from datetime import datetime
from typing import Any, Dict, List, Optional, Tuple

SKILL_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(SKILL_ROOT, "data")
REPORTS_FILE = os.path.join(DATA_DIR, "reports.json")
CONFIG_FILE = os.path.join(DATA_DIR, "config.json")

DEFAULT_CONFIG = {
    "method": "combined",
    "threshold": 3.0,
    "sensitivity": "medium",
    "zscore_threshold": 3.0,
    "iqr_coefficient": 1.5
}

SENSITIVITY_MULTIPLIERS = {
    "low": 1.5,
    "medium": 1.0,
    "high": 0.7
}


def load_config() -> Dict[str, Any]:
    if os.path.exists(CONFIG_FILE):
        with open(CONFIG_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return DEFAULT_CONFIG.copy()


def save_config(config: Dict[str, Any]) -> None:
    os.makedirs(DATA_DIR, exist_ok=True)
    with open(CONFIG_FILE, "w", encoding="utf-8") as f:
        json.dump(config, f, indent=2)


def load_reports() -> List[Dict[str, Any]]:
    if os.path.exists(REPORTS_FILE):
        with open(REPORTS_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return []


def save_reports(reports: List[Dict[str, Any]]) -> None:
    os.makedirs(DATA_DIR, exist_ok=True)
    with open(REPORTS_FILE, "w", encoding="utf-8") as f:
        json.dump(reports, f, indent=2)


def parse_json_input(json_str: str) -> List[float]:
    data = json.loads(json_str)
    if "data" in data:
        values = data["data"]
    elif "values" in data:
        values = data["values"]
    else:
        values = data if isinstance(data, list) else []
    return [float(v) for v in values if isinstance(v, (int, float))]


def parse_csv_file(file_path: str, column: Optional[str] = None) -> List[float]:
    values = []
    with open(file_path, "r", encoding="utf-8") as f:
        lines = f.readlines()
    if not lines:
        return values
    header = lines[0].strip().split(",")
    col_idx = 0
    if column:
        for i, h in enumerate(header):
            if h.strip().lower() == column.lower():
                col_idx = i
                break
    for line in lines[1:]:
        parts = line.strip().split(",")
        if len(parts) > col_idx:
            try:
                values.append(float(parts[col_idx].strip()))
            except ValueError:
                continue
    return values


def parse_text_input(text: str) -> List[float]:
    values = []
    for line in text.strip().split("\n"):
        parts = line.split()
        for part in parts:
            try:
                values.append(float(part.strip()))
            except ValueError:
                continue
    return values


def calculate_zscore_anomalies(values: List[float], threshold: float) -> List[Dict[str, Any]]:
    if len(values) < 2:
        return []
    mean = statistics.mean(values)
    std = statistics.stdev(values)
    if std == 0:
        return []
    anomalies = []
    for i, v in enumerate(values):
        zscore = abs(v - mean) / std
        if zscore > threshold:
            deviation = zscore
            expected_range = [mean - threshold * std, mean + threshold * std]
            anomalies.append({
                "index": i,
                "value": v,
                "expected_range": expected_range,
                "deviation": deviation,
                "type": "spike" if v > mean else "drop",
                "zscore": zscore
            })
    return anomalies


def calculate_iqr_anomalies(values: List[float], coefficient: float) -> List[Dict[str, Any]]:
    if len(values) < 4:
        return []
    sorted_values = sorted(values)
    n = len(sorted_values)
    q1_idx = n // 4
    q3_idx = (3 * n) // 4
    q1 = sorted_values[q1_idx]
    q3 = sorted_values[q3_idx]
    iqr = q3 - q1
    lower_bound = q1 - coefficient * iqr
    upper_bound = q3 + coefficient * iqr
    anomalies = []
    for i, v in enumerate(values):
        if v < lower_bound or v > upper_bound:
            deviation = max(abs(v - lower_bound), abs(v - upper_bound)) / iqr if iqr > 0 else abs(v - (q1 + q3) / 2)
            anomalies.append({
                "index": i,
                "value": v,
                "expected_range": [lower_bound, upper_bound],
                "deviation": deviation,
                "type": "outlier"
            })
    return anomalies


def calculate_trend_anomalies(values: List[float], threshold: float) -> List[Dict[str, Any]]:
    if len(values) < 6:
        return []
    window = 5
    ma_values = []
    for i in range(len(values)):
        start = max(0, i - window + 1)
        end = i + 1
        ma = statistics.mean(values[start:end])
        ma_values.append(ma)
    residuals = [values[i] - ma_values[i] for i in range(len(values))]
    std = statistics.stdev(residuals) if len(residuals) > 1 else 0
    if std == 0:
        return []
    anomalies = []
    for i, v in enumerate(values):
        deviation = abs(residuals[i]) / std
        if deviation > threshold:
            expected_range = [ma_values[i] - threshold * std, ma_values[i] + threshold * std]
            anomalies.append({
                "index": i,
                "value": v,
                "expected_range": expected_range,
                "deviation": deviation,
                "type": "trend_change"
            })
    return anomalies


def determine_severity(deviation: float, threshold: float) -> str:
    if deviation > 2 * threshold:
        return "high"
    elif deviation > threshold:
        return "medium"
    return "low"


def generate_possible_causes(anomaly_type: str, value: float, expected_range: List[float]) -> List[str]:
    causes = []
    if anomaly_type == "spike":
        causes = [
            "Sudden increase in measured quantity",
            "Data entry error or outlier",
            "External event causing temporary surge",
            "Sensor malfunction or calibration issue"
        ]
    elif anomaly_type == "drop":
        causes = [
            "Sudden decrease in measured quantity",
            "Data entry error or missing value",
            "External event causing temporary decline",
            "System or process failure"
        ]
    elif anomaly_type == "outlier":
        causes = [
            "Measurement error",
            "Data corruption or entry mistake",
            "Rare but legitimate extreme value",
            "Different population or process"
        ]
    elif anomaly_type == "trend_change":
        causes = [
            "Change in underlying trend or pattern",
            "Regime shift in the process",
            "External intervention or event",
            "Seasonal or cyclical variation"
        ]
    return causes


def generate_suggestions(anomaly_type: str, severity: str) -> List[str]:
    suggestions = []
    if severity == "high":
        suggestions.append("Immediate investigation recommended")
    suggestions.append("Verify data accuracy and source")
    if anomaly_type in ["spike", "drop"]:
        suggestions.append("Check for one-time events or errors")
    elif anomaly_type == "outlier":
        suggestions.append("Review measurement process")
    elif anomaly_type == "trend_change":
        suggestions.append("Analyze surrounding context and timeline")
    suggestions.append("Compare with historical patterns")
    return suggestions


def detect_anomalies(values: List[float], method: str, threshold: float, iqr_coefficient: float) -> List[Dict[str, Any]]:
    all_anomalies = []
    if method in ["zscore", "combined"]:
        zscore_anomalies = calculate_zscore_anomalies(values, threshold)
        for a in zscore_anomalies:
            a["severity"] = determine_severity(a["deviation"], threshold)
            a["possible_causes"] = generate_possible_causes(a["type"], a["value"], a["expected_range"])
            a["suggestions"] = generate_suggestions(a["type"], a["severity"])
            all_anomalies.append(a)
    if method in ["iqr", "combined"]:
        iqr_anomalies = calculate_iqr_anomalies(values, iqr_coefficient)
        for a in iqr_anomalies:
            a["severity"] = determine_severity(a["deviation"], threshold)
            a["possible_causes"] = generate_possible_causes(a["type"], a["value"], a["expected_range"])
            a["suggestions"] = generate_suggestions(a["type"], a["severity"])
            all_anomalies.append(a)
    if method in ["trend", "combined"]:
        trend_anomalies = calculate_trend_anomalies(values, threshold)
        for a in trend_anomalies:
            a["severity"] = determine_severity(a["deviation"], threshold)
            a["possible_causes"] = generate_possible_causes(a["type"], a["value"], a["expected_range"])
            a["suggestions"] = generate_suggestions(a["type"], a["severity"])
            all_anomalies.append(a)
    seen_indices = {}
    unique_anomalies = []
    for a in all_anomalies:
        key = a["index"]
        if key not in seen_indices:
            seen_indices[key] = a
            unique_anomalies.append(a)
        else:
            existing = seen_indices[key]
            if a["deviation"] > existing["deviation"]:
                unique_anomalies.remove(existing)
                seen_indices[key] = a
                unique_anomalies.append(a)
    unique_anomalies.sort(key=lambda x: x["index"])
    return unique_anomalies


def generate_summary(anomalies: List[Dict[str, Any]]) -> Dict[str, Any]:
    high_count = sum(1 for a in anomalies if a["severity"] == "high")
    medium_count = sum(1 for a in anomalies if a["severity"] == "medium")
    low_count = len(anomalies) - high_count - medium_count
    trend = "stable"
    if len(anomalies) > 0:
        high_ratio = high_count / len(anomalies) if len(anomalies) > 0 else 0
        if high_ratio > 0.5:
            trend = "critical"
        elif high_ratio > 0.2 or medium_count > high_count:
            trend = "concerning"
        else:
            trend = "manageable"
    return {
        "total_anomalies": len(anomalies),
        "high_severity": high_count,
        "medium_severity": medium_count,
        "low_severity": low_count,
        "trend": trend
    }


def cmd_init(args: argparse.Namespace) -> Dict[str, Any]:
    os.makedirs(DATA_DIR, exist_ok=True)
    if not os.path.exists(CONFIG_FILE):
        save_config(DEFAULT_CONFIG.copy())
    if not os.path.exists(REPORTS_FILE):
        save_reports([])
    return {
        "success": True,
        "message": "Data files initialized",
        "files_created": [REPORTS_FILE, CONFIG_FILE]
    }


def cmd_detect(args: argparse.Namespace) -> Dict[str, Any]:
    values = []
    data_info = {}
    if args.json:
        values = parse_json_input(args.json)
        data_info["source"] = "json"
        data_info["input"] = args.json[:100] + "..." if len(args.json) > 100 else args.json
    elif args.file:
        values = parse_csv_file(args.file, args.column)
        data_info["source"] = "file"
        data_info["file"] = args.file
        data_info["column"] = args.column
    elif args.text:
        values = parse_text_input(args.text)
        data_info["source"] = "text"
        data_info["input"] = args.text[:100] + "..." if len(args.text) > 100 else args.text
    if not values:
        return {
            "success": False,
            "error": "No valid data provided or data could not be parsed"
        }
    config = load_config()
    method = args.method or config.get("method", "combined")
    sensitivity = args.sensitivity or config.get("sensitivity", "medium")
    base_threshold = config.get("threshold", 3.0)
    threshold = base_threshold * SENSITIVITY_MULTIPLIERS.get(sensitivity, 1.0)
    iqr_coefficient = config.get("iqr_coefficient", 1.5)
    anomalies = detect_anomalies(values, method, threshold, iqr_coefficient)
    summary = generate_summary(anomalies)
    report_id = f"report_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
    report = {
        "id": report_id,
        "created_at": datetime.now().isoformat(),
        "data_info": data_info,
        "data_points": len(values),
        "detection_config": {
            "method": method,
            "sensitivity": sensitivity,
            "threshold": threshold
        },
        "anomalies": anomalies,
        "summary": summary
    }
    if args.name:
        report["name"] = args.name
    reports = load_reports()
    reports.append(report)
    save_reports(reports)
    return {
        "success": True,
        "report_id": report_id,
        "summary": summary,
        "anomalies_count": len(anomalies),
        "report": report
    }


def cmd_list(args: argparse.Namespace) -> Dict[str, Any]:
    reports = load_reports()
    report_list = []
    for r in reports:
        report_list.append({
            "id": r.get("id"),
            "created_at": r.get("created_at"),
            "name": r.get("name", ""),
            "data_points": r.get("data_points", 0),
            "total_anomalies": r.get("summary", {}).get("total_anomalies", 0),
            "trend": r.get("summary", {}).get("trend", "unknown")
        })
    return {
        "success": True,
        "count": len(report_list),
        "reports": report_list
    }


def cmd_view(args: argparse.Namespace) -> Dict[str, Any]:
    reports = load_reports()
    for r in reports:
        if r.get("id") == args.id:
            return {
                "success": True,
                "report": r
            }
    return {
        "success": False,
        "error": f"Report not found: {args.id}"
    }


def cmd_export(args: argparse.Namespace) -> Dict[str, Any]:
    reports = load_reports()
    report = None
    for r in reports:
        if r.get("id") == args.id:
            report = r
            break
    if not report:
        return {
            "success": False,
            "error": f"Report not found: {args.id}"
        }
    fmt = args.format or "text"
    if fmt == "markdown":
        output = f"# Anomaly Detection Report: {report.get('id')}\n\n"
        output += f"**Created:** {report.get('created_at')}\n\n"
        if report.get('name'):
            output += f"**Name:** {report.get('name')}\n\n"
        output += f"**Data Points:** {report.get('data_points')}\n\n"
        output += f"**Detection Method:** {report.get('detection_config', {}).get('method')}\n\n"
        output += f"**Sensitivity:** {report.get('detection_config', {}).get('sensitivity')}\n\n"
        summary = report.get('summary', {})
        output += "## Summary\n\n"
        output += f"- Total Anomalies: {summary.get('total_anomalies', 0)}\n"
        output += f"- High Severity: {summary.get('high_severity', 0)}\n"
        output += f"- Medium Severity: {summary.get('medium_severity', 0)}\n"
        output += f"- Trend: {summary.get('trend', 'unknown')}\n\n"
        output += "## Anomalies\n\n"
        for a in report.get('anomalies', []):
            output += f"### Index {a.get('index')}\n\n"
            output += f"- **Value:** {a.get('value')}\n"
            output += f"- **Type:** {a.get('type')}\n"
            output += f"- **Severity:** {a.get('severity')}\n"
            output += f"- **Deviation:** {a.get('deviation'):.4f}\n"
            output += f"- **Expected Range:** [{a.get('expected_range', [0, 0])[0]:.4f}, {a.get('expected_range', [0, 0])[1]:.4f}]\n"
            output += f"- **Possible Causes:** {', '.join(a.get('possible_causes', []))}\n"
            output += f"- **Suggestions:** {', '.join(a.get('suggestions', []))}\n\n"
    elif fmt == "html":
        output = f"<!DOCTYPE html>\n<html>\n<head><title>Anomaly Report {report.get('id')}</title></head>\n<body>\n"
        output += f"<h1>Anomaly Detection Report: {report.get('id')}</h1>\n"
        output += f"<p><strong>Created:</strong> {report.get('created_at')}</p>\n"
        if report.get('name'):
            output += f"<p><strong>Name:</strong> {report.get('name')}</p>\n"
        output += f"<p><strong>Data Points:</strong> {report.get('data_points')}</p>\n"
        summary = report.get('summary', {})
        output += "<h2>Summary</h2>\n<ul>\n"
        output += f"<li>Total Anomalies: {summary.get('total_anomalies', 0)}</li>\n"
        output += f"<li>High Severity: {summary.get('high_severity', 0)}</li>\n"
        output += f"<li>Medium Severity: {summary.get('medium_severity', 0)}</li>\n"
        output += f"<li>Trend: {summary.get('trend', 'unknown')}</li>\n</ul>\n"
        output += "<h2>Anomalies</h2>\n"
        for a in report.get('anomalies', []):
            output += f"<h3>Index {a.get('index')}</h3>\n"
            output += f"<p><strong>Value:</strong> {a.get('value')}</p>\n"
            output += f"<p><strong>Type:</strong> {a.get('type')}</p>\n"
            output += f"<p><strong>Severity:</strong> {a.get('severity')}</p>\n"
            output += f"<p><strong>Deviation:</strong> {a.get('deviation'):.4f}</p>\n"
            output += f"<p><strong>Expected Range:</strong> [{a.get('expected_range', [0, 0])[0]:.4f}, {a.get('expected_range', [0, 0])[1]:.4f}]</p>\n"
            output += f"<p><strong>Possible Causes:</strong> {', '.join(a.get('possible_causes', []))}</p>\n"
            output += f"<p><strong>Suggestions:</strong> {', '.join(a.get('suggestions', []))}</p>\n"
        output += "</body>\n</html>"
    else:
        output = f"Anomaly Detection Report: {report.get('id')}\n"
        output += f"Created: {report.get('created_at')}\n"
        if report.get('name'):
            output += f"Name: {report.get('name')}\n"
        output += f"Data Points: {report.get('data_points')}\n"
        summary = report.get('summary', {})
        output += f"\nSummary:\n"
        output += f"  Total Anomalies: {summary.get('total_anomalies', 0)}\n"
        output += f"  High Severity: {summary.get('high_severity', 0)}\n"
        output += f"  Medium Severity: {summary.get('medium_severity', 0)}\n"
        output += f"  Trend: {summary.get('trend', 'unknown')}\n"
        output += f"\nAnomalies:\n"
        for a in report.get('anomalies', []):
            output += f"  Index {a.get('index')}: Value={a.get('value')}, Type={a.get('type')}, Severity={a.get('severity')}\n"
    return {
        "success": True,
        "format": fmt,
        "report_id": args.id,
        "output": output
    }


def cmd_config_show(args: argparse.Namespace) -> Dict[str, Any]:
    config = load_config()
    return {
        "success": True,
        "config": config
    }


def cmd_config_set(args: argparse.Namespace) -> Dict[str, Any]:
    config = load_config()
    if args.threshold is not None:
        config["threshold"] = args.threshold
        config["zscore_threshold"] = args.threshold
    if args.method is not None:
        config["method"] = args.method
    save_config(config)
    return {
        "success": True,
        "message": "Configuration updated",
        "config": config
    }


def main():
    parser = argparse.ArgumentParser(description="Data Anomaly Detection Tool")
    subparsers = parser.add_subparsers(dest="command", help="Available commands")
    init_parser = subparsers.add_parser("init", help="Initialize data files")
    detect_parser = subparsers.add_parser("detect", help="Detect anomalies in data")
    detect_parser.add_argument("--json", type=str, help="JSON data input")
    detect_parser.add_argument("--file", type=str, help="File path for CSV data")
    detect_parser.add_argument("--text", type=str, help="Text data input")
    detect_parser.add_argument("--column", type=str, help="Column name for CSV")
    detect_parser.add_argument("--method", choices=["zscore", "iqr", "trend", "combined"], help="Detection method")
    detect_parser.add_argument("--sensitivity", choices=["low", "medium", "high"], help="Detection sensitivity")
    detect_parser.add_argument("--name", type=str, help="Report name")
    list_parser = subparsers.add_parser("list", help="List historical reports")
    view_parser = subparsers.add_parser("view", help="View specific report")
    view_parser.add_argument("--id", type=str, required=True, help="Report ID")
    export_parser = subparsers.add_parser("export", help="Export report")
    export_parser.add_argument("--id", type=str, required=True, help="Report ID")
    export_parser.add_argument("--format", choices=["markdown", "html", "text"], default="text", help="Export format")
    config_parser = subparsers.add_parser("config", help="Configuration management")
    config_subparsers = config_parser.add_subparsers(dest="config_command", help="Config commands")
    config_show_parser = config_subparsers.add_parser("show", help="Show current config")
    config_set_parser = config_subparsers.add_parser("set", help="Update config")
    config_set_parser.add_argument("--threshold", type=float, help="Detection threshold")
    config_set_parser.add_argument("--method", choices=["zscore", "iqr", "trend", "combined"], help="Default detection method")
    args = parser.parse_args()
    result = {}
    if args.command == "init":
        result = cmd_init(args)
    elif args.command == "detect":
        result = cmd_detect(args)
    elif args.command == "list":
        result = cmd_list(args)
    elif args.command == "view":
        result = cmd_view(args)
    elif args.command == "export":
        result = cmd_export(args)
    elif args.command == "config":
        if args.config_command == "show":
            result = cmd_config_show(args)
        elif args.config_command == "set":
            result = cmd_config_set(args)
        else:
            result = {"success": False, "error": "Unknown config command"}
    else:
        result = {"success": False, "error": "Unknown command"}
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
