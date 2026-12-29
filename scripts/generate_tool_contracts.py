#!/usr/bin/env python3
"""Generate docs/tool_contracts.json from server.py + static metadata.

Run from the repository root:
    python scripts/generate_tool_contracts.py
"""
import ast
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SERVER = ROOT / "mq-mcp" / "server.py"
OUT = ROOT / "docs" / "tool_contracts.json"

# Static metadata that cannot be derived from server.py type annotations.
# class: A=read-only repo, B=read-only external, C=write, D=subprocess/app
# resolver: which path resolver the tool uses (or "none")
# write: does the tool modify files on disk
# subprocess: does the tool spawn external processes
# side_effects: observable effects beyond the return value
TOOL_META: dict[str, dict] = {
    "github_merge_preflight": {"class": "B", "resolver": "GitHub validated repo/PR", "write": False, "subprocess": True, "side_effects": ["network"]},
    "github_merge_approved": {"class": "D", "resolver": "mq-agent private approval broker", "write": True, "subprocess": True, "side_effects": ["github-pr-merge", "approval-intent-write", "network"]},
    "analyze_csv":            {"class": "A", "resolver": "resolve_repo_file",           "write": False, "subprocess": False, "side_effects": []},
    "git_diff":               {"class": "A", "resolver": "run_repo_command",             "write": False, "subprocess": True,  "side_effects": []},
    "git_status":             {"class": "A", "resolver": "run_repo_command",             "write": False, "subprocess": True,  "side_effects": []},
    "list_local_repos":       {"class": "A", "resolver": "none",                         "write": False, "subprocess": False, "side_effects": []},
    "list_openable_apps":     {"class": "A", "resolver": "none",                         "write": False, "subprocess": False, "side_effects": []},
    "list_repo_files":        {"class": "A", "resolver": "none",                         "write": False, "subprocess": False, "side_effects": []},
    "read_repo_file":         {"class": "A", "resolver": "resolve_repo_file",           "write": False, "subprocess": False, "side_effects": []},
    "search_repo":            {"class": "A", "resolver": "run_repo_command",             "write": False, "subprocess": True,  "side_effects": []},
    "tool_safety_report":     {"class": "A", "resolver": "none",                         "write": False, "subprocess": False, "side_effects": []},
    "shell_exec":             {"class": "D", "resolver": "none",                         "write": False, "subprocess": True,  "side_effects": ["subprocess", "arbitrary-execution"]},

    "analyze_guitar_pro":     {"class": "B", "resolver": "resolve_allowed_local_file",  "write": False, "subprocess": False, "side_effects": []},
    "check_port":             {"class": "B", "resolver": "none",                         "write": False, "subprocess": True,  "side_effects": []},
    "find_large_files":       {"class": "B", "resolver": "none",                         "write": False, "subprocess": True,  "side_effects": []},
    "find_recent_files":      {"class": "B", "resolver": "none",                         "write": False, "subprocess": True,  "side_effects": []},
    "get_battery_status":     {"class": "B", "resolver": "none",                         "write": False, "subprocess": True,  "side_effects": []},
    "get_clipboard":          {"class": "B", "resolver": "none",                         "write": False, "subprocess": False, "side_effects": ["clipboard-read"]},
    "get_public_ip":          {"class": "B", "resolver": "none",                         "write": False, "subprocess": False, "side_effects": ["network"]},
    "get_system_resources":   {"class": "B", "resolver": "none",                         "write": False, "subprocess": False, "side_effects": []},
    "get_todays_events":      {"class": "B", "resolver": "none",                         "write": False, "subprocess": True,  "side_effects": []},
    "get_wifi_info":          {"class": "B", "resolver": "none",                         "write": False, "subprocess": True,  "side_effects": []},
    "list_running_apps":      {"class": "B", "resolver": "none",                         "write": False, "subprocess": True,  "side_effects": []},
    "repo_signal_analyze":    {"class": "B", "resolver": "resolve_allowed_local_file",  "write": False, "subprocess": True,  "side_effects": []},
    "repo_signal_checklist":  {"class": "B", "resolver": "resolve_allowed_local_file",  "write": False, "subprocess": True,  "side_effects": []},
    "repo_signal_doctor_json":{"class": "B", "resolver": "resolve_allowed_local_file",  "write": False, "subprocess": True,  "side_effects": []},
    "repo_signal_inspect":    {"class": "B", "resolver": "resolve_allowed_local_file",  "write": False, "subprocess": True,  "side_effects": []},
    "repo_signal_positioning":{"class": "B", "resolver": "resolve_allowed_local_file",  "write": False, "subprocess": True,  "side_effects": []},
    "repo_signal_report":     {"class": "B", "resolver": "resolve_allowed_local_file",  "write": False, "subprocess": True,  "side_effects": []},
    "repo_signal_suggest":    {"class": "B", "resolver": "resolve_allowed_local_file",  "write": False, "subprocess": True,  "side_effects": []},
    "ums_audit_log":          {"class": "B", "resolver": "MQ_UMS_DIR",                  "write": False, "subprocess": False, "side_effects": []},
    "ums_command_catalog":    {"class": "B", "resolver": "MQ_UMS_DIR",                  "write": False, "subprocess": False, "side_effects": []},
    "mq_route_inspect":       {"class": "B", "resolver": "none",                         "write": False, "subprocess": True,  "side_effects": []},
    # mq-agent route shadow appends each outcome to its local evidence store,
    # so this tool makes a persistent write and cannot stay Class B.
    "mq_route_shadow":        {"class": "C", "resolver": "none",                         "write": True,  "subprocess": True,  "side_effects": ["file-write"]},
    "mq_context_pack":        {"class": "B", "resolver": "none",                         "write": False, "subprocess": True,  "side_effects": []},
    "mq_route_verify":        {"class": "B", "resolver": "none",                         "write": False, "subprocess": False, "side_effects": []},
    "mq_route_report":        {"class": "B", "resolver": "resolve_allowed_local_file",   "write": False, "subprocess": True,  "side_effects": []},
    "mq_stack_cockpit":        {"class": "A", "resolver": "mq_agent_stack_bridge",                            "write": False, "subprocess": True,  "side_effects": []},
    "mq_feedback_status":      {"class": "A", "resolver": "mq_agent_feedback_bridge",                         "write": False, "subprocess": True,  "side_effects": []},
    "mq_feedback_inspect":     {"class": "A", "resolver": "mq_agent_feedback_bridge",                         "write": False, "subprocess": True,  "side_effects": []},
    "mq_feedback_compare":     {"class": "A", "resolver": "mq_agent_feedback_bridge",                         "write": False, "subprocess": True,  "side_effects": []},
    "mq_feedback_report":      {"class": "A", "resolver": "mq_agent_feedback_bridge",                         "write": False, "subprocess": True,  "side_effects": []},
    "mq_feedback_candidates":  {"class": "A", "resolver": "mq_agent_feedback_bridge",                         "write": False, "subprocess": True,  "side_effects": []},
    "mq_feedback_run":         {"class": "C", "resolver": "resolve_allowed_local_file",   "write": True,  "subprocess": True,  "side_effects": ["feedback-evidence-write", "bounded-compute"]},

    "edit_image":             {"class": "C", "resolver": "resolve_allowed_local_file",  "write": True,  "subprocess": False, "side_effects": ["file-write"]},
    "set_clipboard":          {"class": "C", "resolver": "none",                         "write": True,  "subprocess": True,  "side_effects": ["clipboard-write"]},
    "take_screenshot":        {"class": "C", "resolver": "none",                         "write": True,  "subprocess": True,  "side_effects": ["file-write", "screen"]},
    "update_repo_file":       {"class": "C", "resolver": "resolve_repo_file",           "write": True,  "subprocess": False, "side_effects": ["file-write"]},

    "create_note":            {"class": "D", "resolver": "none", "write": True,  "subprocess": True,  "side_effects": ["app-launch", "note-write"]},
    "hal_repo_report":        {"class": "D", "resolver": "none", "write": False, "subprocess": True,  "side_effects": ["subprocess"]},
    "lock_screen":            {"class": "D", "resolver": "none", "write": False, "subprocess": True,  "side_effects": ["system"]},
    "quit_app":               {"class": "D", "resolver": "none", "write": False, "subprocess": True,  "side_effects": ["app-quit"]},
    "list_skills":            {"class": "B", "resolver": "fixed allowlist (bridget_skills/, MQ_MCP_SKILL_DIRS)", "write": False, "subprocess": False, "side_effects": []},
    "load_skill":             {"class": "B", "resolver": "fixed allowlist (bridget_skills/, MQ_MCP_SKILL_DIRS)", "write": False, "subprocess": False, "side_effects": []},
    "open_app":               {"class": "D", "resolver": "none", "write": False, "subprocess": True,  "side_effects": ["app-launch"]},
    "open_chrome":            {"class": "D", "resolver": "none", "write": False, "subprocess": True,  "side_effects": ["app-launch"]},
    "open_finder":            {"class": "D", "resolver": "none", "write": False, "subprocess": True,  "side_effects": ["app-launch"]},
    "open_in_app":            {"class": "D", "resolver": "resolve_allowed_local_file",  "write": False, "subprocess": True,  "side_effects": ["app-launch"]},
    "open_messages":          {"class": "D", "resolver": "none", "write": False, "subprocess": True,  "side_effects": ["app-launch"]},
    "open_repo_terminal":     {"class": "D", "resolver": "none", "write": False, "subprocess": True,  "side_effects": ["app-launch"]},
    "open_spotify":           {"class": "D", "resolver": "none", "write": False, "subprocess": True,  "side_effects": ["app-launch"]},
    "open_terminal":          {"class": "D", "resolver": "none", "write": False, "subprocess": True,  "side_effects": ["app-launch"]},
    "open_url":               {"class": "D", "resolver": "none", "write": False, "subprocess": True,  "side_effects": ["app-launch"]},
    "open_vscode":            {"class": "D", "resolver": "none", "write": False, "subprocess": True,  "side_effects": ["app-launch"]},
    "run_mqlaunch":           {"class": "D", "resolver": "none", "write": False, "subprocess": True,  "side_effects": ["app-launch", "subprocess"]},
    "run_tests":              {"class": "D", "resolver": "none", "write": False, "subprocess": True,  "side_effects": ["subprocess"]},
    "set_reminder":           {"class": "D", "resolver": "none", "write": True,  "subprocess": True,  "side_effects": ["app-launch", "reminder-write"]},
    "set_volume":             {"class": "D", "resolver": "none", "write": False, "subprocess": True,  "side_effects": ["system", "audio"]},
    "set_wallpaper":          {"class": "D", "resolver": "none", "write": False, "subprocess": True,  "side_effects": ["system"]},
    "show_notification":      {"class": "D", "resolver": "none", "write": False, "subprocess": True,  "side_effects": ["notification"]},
    "speak_text":             {"class": "D", "resolver": "none", "write": False, "subprocess": True,  "side_effects": ["audio"]},
    "toggle_dark_mode":       {"class": "D", "resolver": "none", "write": False, "subprocess": True,  "side_effects": ["system"]},
    "validate_project":       {"class": "D", "resolver": "none", "write": False, "subprocess": True,  "side_effects": ["subprocess"]},

    # Review engine tools (v1.1.0–v1.4.0)
    "review_file":            {"class": "B", "resolver": "resolve_allowed_local_file",  "write": False, "subprocess": False, "side_effects": ["review-memory-write", "openai-api"]},
    "review_diff":            {"class": "A", "resolver": "none",                         "write": False, "subprocess": False, "side_effects": ["openai-api"]},
    "review_repo":            {"class": "B", "resolver": "resolve_allowed_local_file",  "write": False, "subprocess": False, "side_effects": ["review-memory-write", "openai-api"]},
    "review_perception":      {"class": "B", "resolver": "resolve_allowed_local_file",  "write": False, "subprocess": True,  "side_effects": ["openai-api"]},
    "get_last_review":        {"class": "A", "resolver": "resolve_repo_file",           "write": False, "subprocess": False, "side_effects": []},
    "list_review_history":    {"class": "A", "resolver": "none",                         "write": False, "subprocess": False, "side_effects": []},
    "list_review_contracts":  {"class": "A", "resolver": "none",                         "write": False, "subprocess": False, "side_effects": []},
    "build_repo_context":     {"class": "C", "resolver": "none",                         "write": True,  "subprocess": True,  "side_effects": ["context-file-write"]},
    "detect_architecture_drift": {"class": "A", "resolver": "none",                     "write": False, "subprocess": False, "side_effects": []},
    "list_architecture_docs": {"class": "A", "resolver": "none",                         "write": False, "subprocess": False, "side_effects": []},
    "review_architecture_doc": {"class": "A", "resolver": "resolve_repo_file",          "write": False, "subprocess": False, "side_effects": ["openai-api"]},
    "review_runtime_contract": {"class": "A", "resolver": "none",                       "write": False, "subprocess": False, "side_effects": ["openai-api"]},
    "validate_orchestration_contract": {"class": "A", "resolver": "none",               "write": False, "subprocess": False, "side_effects": []},
    "release_gate_run":          {"class": "A", "resolver": "none",                     "write": False, "subprocess": False, "side_effects": []},

    # Architecture memory tools (v1.2.0)
    "list_architecture_decisions": {"class": "A", "resolver": "none",                   "write": False, "subprocess": False, "side_effects": []},
    "get_architecture_decision":   {"class": "A", "resolver": "none",                   "write": False, "subprocess": False, "side_effects": []},
    "record_architecture_decision": {"class": "C", "resolver": "resolve_repo_file",     "write": True,  "subprocess": False, "side_effects": ["file-write"]},
    "extract_coding_conventions":  {"class": "C", "resolver": "none",                   "write": True,  "subprocess": False, "side_effects": ["file-write", "openai-api"]},

    # Semantic memory tools (v1.4.0)
    "store_semantic_memory":       {"class": "C", "resolver": "none",                   "write": True,  "subprocess": False, "side_effects": ["file-write"]},
    "search_semantic_memory":      {"class": "A", "resolver": "none",                   "write": False, "subprocess": False, "side_effects": []},
    "get_semantic_memory":         {"class": "A", "resolver": "none",                   "write": False, "subprocess": False, "side_effects": []},
    "list_semantic_memory":        {"class": "A", "resolver": "none",                   "write": False, "subprocess": False, "side_effects": []},
    "bootstrap_semantic_memory":   {"class": "C", "resolver": "none",                   "write": True,  "subprocess": False, "side_effects": ["file-write"]},

    # Generated artifact tools (v1.6.0)
    "export_symbol_index":         {"class": "C", "resolver": "none",                   "write": True,  "subprocess": False, "side_effects": ["file-write"]},
    "repo_signal_status":          {"class": "A", "resolver": "none",                   "write": False, "subprocess": False, "side_effects": []},

    # Risk analysis tools (v1.7.0)
    "risk_review_file":            {"class": "A", "resolver": "resolve_repo_file",      "write": False, "subprocess": False, "side_effects": ["review-memory-write", "openai-api"]},
    "risk_review_diff":            {"class": "A", "resolver": "none",                   "write": False, "subprocess": False, "side_effects": ["review-memory-write", "openai-api"]},
    "review_patch":                {"class": "A", "resolver": "none",                   "write": False, "subprocess": False, "side_effects": ["openai-api"]},
    "risk_review_repo":            {"class": "A", "resolver": "resolve_repo_file",      "write": False, "subprocess": False, "side_effects": ["review-memory-write", "openai-api"]},

    # Skill discovery tool (v1.8.0+)
    "list_review_skills":          {"class": "A", "resolver": "none",                   "write": False, "subprocess": False, "side_effects": []},

    # Learn layer (v1.9.0 / v1.10.0)
    "record_learning":             {"class": "C", "resolver": "none",                   "write": True,  "subprocess": False, "side_effects": ["file-write"]},
    "learn_inbox_drop":            {"class": "C", "resolver": "none",                   "write": True,  "subprocess": False, "side_effects": ["file-write"]},
    "list_learnings":              {"class": "A", "resolver": "none",                   "write": False, "subprocess": False, "side_effects": []},
    "get_learning":                {"class": "A", "resolver": "none",                   "write": False, "subprocess": False, "side_effects": []},
    "explain_learned_pattern":     {"class": "A", "resolver": "none",                   "write": False, "subprocess": False, "side_effects": []},
    "search_learnings":            {"class": "A", "resolver": "none",                   "write": False, "subprocess": False, "side_effects": []},
    "search_learned_patterns":     {"class": "A", "resolver": "none",                   "write": False, "subprocess": False, "side_effects": []},
    "summarize_learnings":         {"class": "A", "resolver": "none",                   "write": False, "subprocess": False, "side_effects": []},
    "learn_hygiene":               {"class": "A", "resolver": "none",                   "write": False, "subprocess": False, "side_effects": []},
    "promote_learning":            {"class": "A", "resolver": "none",                   "write": False, "subprocess": False, "side_effects": []},
    "learning_status":             {"class": "A", "resolver": "none",                   "write": False, "subprocess": False, "side_effects": []},
    "learn_status":                {"class": "A", "resolver": "none",                   "write": False, "subprocess": False, "side_effects": []},
    "learn_inbox":                 {"class": "A", "resolver": "none",                   "write": False, "subprocess": False, "side_effects": []},
    "learn_inbox_draft":         {"class": "A", "resolver": "none",                   "write": False, "subprocess": False, "side_effects": []},
    "learn_from_review":           {"class": "C", "resolver": "resolve_repo_file",      "write": True,  "subprocess": False, "side_effects": ["file-write"]},
    "learn_from_diff":             {"class": "C", "resolver": "none",                   "write": True,  "subprocess": True,  "side_effects": ["file-write"]},
    "bootstrap_learning_memory":   {"class": "C", "resolver": "none",                   "write": True,  "subprocess": False, "side_effects": ["file-write"]},
    "ollama_learn_status":         {"class": "B", "resolver": "none",                   "write": False, "subprocess": False, "side_effects": []},
    "ollama_learn_extract":        {"class": "B", "resolver": "none",                   "write": False, "subprocess": False, "side_effects": []},
    "learn_extract_from_last_review": {"class": "B", "resolver": "resolve_repo_file",  "write": False, "subprocess": False, "side_effects": []},
    "learn_queue_from_last_review": {"class": "C", "resolver": "resolve_repo_file",    "write": True,  "subprocess": False, "side_effects": ["file-write"]},

    # Brain / mqobsidian tools (v1.11.0)
    "brain_status":                 {"class": "A", "resolver": "none",                   "write": False, "subprocess": False, "side_effects": []},
    "brain_record_decision":        {"class": "C", "resolver": "none",                   "write": True,  "subprocess": False, "side_effects": ["file-write"]},
    "brain_record_review":          {"class": "C", "resolver": "none",                   "write": True,  "subprocess": False, "side_effects": ["file-write"]},
    "brain_record_session":         {"class": "C", "resolver": "none",                   "write": True,  "subprocess": False, "side_effects": ["file-write"]},
    "brain_record_learning":        {"class": "C", "resolver": "none",                   "write": True,  "subprocess": False, "side_effects": ["file-write"]},
    "brain_promote_learning":       {"class": "C", "resolver": "none",                   "write": True,  "subprocess": False, "side_effects": ["file-write"]},

    # mqlaunch bridge tools (v1.9.0)
    "run_mqlaunch_doctor":         {"class": "D", "resolver": "none",                   "write": False, "subprocess": True,  "side_effects": ["subprocess"]},
    "run_mqlaunch_selftest":       {"class": "D", "resolver": "none",                   "write": False, "subprocess": True,  "side_effects": ["subprocess"]},
    "run_mqlaunch_release_check":  {"class": "D", "resolver": "none",                   "write": False, "subprocess": True,  "side_effects": ["subprocess"]},
    "run_mqlaunch_version":        {"class": "D", "resolver": "none",                   "write": False, "subprocess": True,  "side_effects": ["subprocess"]},
    "run_mqlaunch_system_check":   {"class": "D", "resolver": "none",                   "write": False, "subprocess": True,  "side_effects": ["subprocess"]},
    "run_mqlaunch_perf":           {"class": "D", "resolver": "none",                   "write": False, "subprocess": True,  "side_effects": ["subprocess"]},
    "run_mqlaunch_demo":           {"class": "D", "resolver": "none",                   "write": False, "subprocess": True,  "side_effects": ["subprocess"]},
    "run_mqlaunch_bundle":         {"class": "D", "resolver": "none",                   "write": True,  "subprocess": True,  "side_effects": ["subprocess", "file-write"]},
    "run_mqlaunch_ask":            {"class": "D", "resolver": "none",                   "write": False, "subprocess": True,  "side_effects": ["subprocess", "openai-api"]},

    # Structured architecture and image analysis tools
    "zephyr_validate":             {"class": "B", "resolver": "resolve_allowed_local_file", "write": False, "subprocess": True, "side_effects": ["subprocess"]},
    "zephyr_review":               {"class": "B", "resolver": "resolve_allowed_local_file", "write": False, "subprocess": True, "side_effects": ["subprocess"]},
    "zephyr_analyze":              {"class": "B", "resolver": "resolve_allowed_local_file", "write": False, "subprocess": True, "side_effects": ["subprocess"]},
    "zephyr_diff":                 {"class": "B", "resolver": "resolve_allowed_local_file", "write": False, "subprocess": True, "side_effects": ["subprocess"]},
    "image_observe_architecture":  {"class": "B", "resolver": "resolve_allowed_local_file", "write": False, "subprocess": True, "side_effects": ["subprocess"]},
    "image_analyze_ui":            {"class": "B", "resolver": "resolve_allowed_local_file", "write": False, "subprocess": True, "side_effects": ["subprocess"]},
    "image_analyze":               {"class": "B", "resolver": "resolve_allowed_local_file", "write": False, "subprocess": True, "side_effects": ["subprocess"]},
}


def extract_tools(source: str) -> dict[str, str]:
    """Extract {name: first_docstring_line} for every @mcp.tool() function."""
    tree = ast.parse(source)
    tools: dict[str, str] = {}
    for node in ast.walk(tree):
        if not isinstance(node, ast.FunctionDef):
            continue
        decorated = any(
            (isinstance(d, ast.Call) and isinstance(d.func, ast.Attribute) and d.func.attr == "tool")
            or (isinstance(d, ast.Attribute) and d.attr == "tool")
            for d in node.decorator_list
        )
        if not decorated:
            continue
        doc = ast.get_docstring(node) or ""
        first_line = doc.splitlines()[0].strip() if doc else ""
        tools[node.name] = first_line
    return tools


def main() -> int:
    source = SERVER.read_text(encoding="utf-8")
    server_tools = extract_tools(source)

    missing_meta = sorted(set(server_tools) - set(TOOL_META))
    extra_meta = sorted(set(TOOL_META) - set(server_tools))

    if missing_meta:
        print(f"ERROR: tools in server.py with no metadata entry: {missing_meta}", file=sys.stderr)
    if extra_meta:
        print(f"WARNING: metadata entries with no matching server.py tool: {extra_meta}", file=sys.stderr)
    if missing_meta:
        return 1

    tools = []
    for name in sorted(server_tools):
        meta = TOOL_META[name]
        tools.append({
            "name": name,
            "class": meta["class"],
            "description": server_tools[name],
            "resolver": meta["resolver"],
            "write": meta["write"],
            "subprocess": meta["subprocess"],
            "side_effects": meta["side_effects"],
            "examples": [],
        })

    contract = {
        "schema_version": "tool-contracts.v1",
        "mq_mcp_version": (ROOT / "VERSION").read_text().strip(),
        "tool_count": len(tools),
        "tools": tools,
    }

    OUT.write_text(json.dumps(contract, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"OK: wrote {len(tools)} tool contracts to {OUT.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
