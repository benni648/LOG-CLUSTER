"""LogCluster — Universal Log Pattern Grouping dashboard."""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import streamlit as st

import ui
from dashboard import analyze
from logcluster import extract_log_data, read_dataset

MAX_INPUT_BYTES = 10 * 1024 * 1024
SAMPLE_LOGS = """2025-03-08 00:12:04 INFO WebServer - GET /api/orders/4821 200 34ms
2025-03-08 00:38:19 INFO PaymentService - Retrying request id=8f14e45f
2025-03-08 01:02:41 ERROR PaymentService - Timeout connecting to 10.0.1.12
2025-03-08 01:27:53 WARN AuthService - Login failed for user alice from 192.168.1.42
2025-03-08 01:55:08 INFO Scheduler - Job cleanup completed in 124ms
2025-03-08 02:14:22 INFO WebServer - GET /api/orders/7193 200 29ms
2025-03-08 02:41:37 ERROR Database - Connection pool exhausted after 30 seconds
2025-03-08 03:05:49 INFO PaymentService - Retrying request id=9a71cde2
2025-03-08 03:33:02 WARN AuthService - Login failed for user bob from 192.168.1.55
2025-03-08 03:58:16 INFO Scheduler - Job cleanup completed in 98ms
2025-03-08 04:21:28 INFO WebServer - GET /api/orders/9284 200 31ms
2025-03-08 04:47:44 ERROR PaymentService - Timeout connecting to 10.0.1.15
2025-03-08 05:10:57 INFO CacheService - Cache warm-up finished in 212ms
2025-03-08 05:36:09 WARN Storage - Disk usage at 91 percent on volume /data
2025-03-08 06:01:23 INFO WebServer - GET /api/cart/3341 200 18ms
2025-03-08 06:29:38 ERROR Database - Connection pool exhausted after 30 seconds
2025-03-08 06:54:51 INFO PaymentService - Payment captured txn=7f3a91 amount=249.99
2025-03-08 07:19:06 INFO Scheduler - Job cleanup completed in 154ms
2025-03-08 07:44:18 WARN AuthService - Login failed for user carol from 192.168.1.61
2025-03-08 08:09:32 INFO WebServer - GET /api/orders/5510 200 27ms
2025-03-08 08:35:47 ERROR PaymentService - Timeout connecting to 10.0.2.21
2025-03-08 09:02:03 INFO DeployBot - Rollout paused waiting for manual approval
2025-03-08 09:28:16 INFO CacheService - Cache warm-up finished in 188ms
2025-03-08 09:53:29 INFO WebServer - GET /api/orders/6602 200 33ms
2025-03-08 10:20:44 ERROR Database - Connection pool exhausted after 30 seconds
2025-03-08 10:46:57 INFO PaymentService - Payment captured txn=2c8d40 amount=89.50
2025-03-08 11:12:09 WARN AuthService - Login failed for user dave from 192.168.1.77
2025-03-08 11:39:23 INFO Scheduler - Job cleanup completed in 111ms
2025-03-08 12:05:36 INFO WebServer - GET /api/cart/8894 200 21ms
2025-03-08 12:31:49 ERROR PaymentService - Timeout connecting to 10.0.1.12
2025-03-08 13:00:02 INFO PaymentService - Retrying request id=3b9f7c21
2025-03-08 14:18:27 CRITICAL Kernel - Uncorrectable memory error on CPU 2
2025-03-08 15:44:51 ERROR AuthService - Refresh token revoked for tenant acme-corp
2025-03-08 17:02:14 INFO WebServer - GET /api/orders/1123 200 30ms
2025-03-08 18:26:38 INFO Scheduler - Job cleanup completed in 87ms
2025-03-08 20:05:12 WARN AuthService - Login failed for user erin from 192.168.1.90
2025-03-08 21:48:29 INFO WebServer - GET /api/orders/7734 200 36ms
2025-03-08 23:12:46 INFO PaymentService - Retrying request id=5d2e8a1b"""


def _sample_dataset() -> pd.DataFrame:
    rows = []
    for line in SAMPLE_LOGS.splitlines():
        date, time, message = line.split(" ", 2)
        rows.append({"timestamp": f"{date} {time}", "message": message})
    return pd.DataFrame(rows)


SAMPLE_DATASET = _sample_dataset()
SAMPLE_DATASET_CSV = SAMPLE_DATASET.to_csv(index=False).encode("utf-8")


def _load_loghub_benchmark() -> tuple[str, tuple[str, ...]]:
    data_dir = Path(__file__).parent / "data"
    raw_path = data_dir / "linux_2k.log"
    labels_path = data_dir / "linux_2k.log_structured.csv"
    raw_logs = raw_path.read_text(encoding="utf-8")
    dataset = read_dataset(labels_path.name, labels_path.read_bytes())
    if "EventTemplate" not in dataset.columns:
        raise ValueError("The bundled LogHub data is missing EventTemplate reference labels.")

    messages = [line.strip() for line in raw_logs.splitlines() if line.strip()]
    labels = tuple(dataset["EventTemplate"].fillna("").astype(str).str.strip())
    if len(messages) != len(labels):
        raise ValueError(
            "The bundled LogHub messages and reference labels have different row counts."
        )
    if "Content" not in dataset.columns or not all(
        str(content).strip() in message
        for content, message in zip(dataset["Content"].fillna(""), messages)
    ):
        raise ValueError(
            "The bundled LogHub reference rows do not align with the raw log messages."
        )
    return "\n".join(messages), labels


def _load_loghub_benchmark_into_session() -> None:
    try:
        benchmark_text, benchmark_labels = _load_loghub_benchmark()
    except (OSError, ValueError, UnicodeDecodeError, pd.errors.ParserError) as error:
        st.session_state.loghub_load_error = str(error)
        return
    st.session_state.log_text = benchmark_text
    st.session_state.draft_text = benchmark_text
    st.session_state.ground_truth_labels = benchmark_labels
    st.session_state.page = "evaluation"


PAGE_META = {
    "overview": "Search logs, patterns, or clusters…",
    "upload": None,
    "explorer": "Search patterns or example log lines…",
    "clusters": "Search clusters…",
    "rare": "Search rare events…",
    "analytics": "Search patterns…",
    "evaluation": None,
    "settings": None,
}

def render(markup: str) -> None:
    """Render trusted dashboard markup (inline SVG survives only through markdown)."""
    st.markdown(markup, unsafe_allow_html=True)


st.set_page_config(
    page_title="LogCluster — Universal Log Pattern Grouping",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)
for state_key, default in (
    ("page", "overview"),
    ("log_text", SAMPLE_LOGS),
    ("similarity", 0.68),
    ("min_samples", 2),
    ("theme", "light"),
    ("notifications_read", False),
    ("ground_truth_labels", None),
):
    st.session_state.setdefault(state_key, default)

render(f"<style>{ui.styles(st.session_state.theme)}</style>")

# Index the entries instead of unpacking a fixed arity so a cached, older
# ui module in a running Streamlit server cannot break the app on rerun.
nav_items = [(entry[0], entry[1]) for entry in ui.NAV]

if st.session_state.page not in dict(nav_items):
    st.session_state.page = "overview"

with st.sidebar:
    render(ui.brand_html())
    with st.container(key="nav"):
        for nav_key, nav_label in nav_items:
            if st.button(
                nav_label,
                key=f"nav_{nav_key}",
                type="primary" if st.session_state.page == nav_key else "tertiary",
                width="stretch",
            ):
                st.session_state.page = nav_key
                st.rerun()
    render(ui.sidebar_footer_html())


@st.cache_data(show_spinner=False)
def _analyze(
    text: str,
    similarity: float,
    min_samples: int,
    ground_truth_labels: tuple[str, ...] | None,
):
    return analyze(
        text,
        similarity=similarity,
        min_samples=min_samples,
        ground_truth_labels=ground_truth_labels,
    )


try:
    analysis = _analyze(
        st.session_state.log_text,
        float(st.session_state.similarity),
        int(st.session_state.min_samples),
        st.session_state.ground_truth_labels,
    )
except ValueError as error:
    render(ui.alert(f"Could not analyze these logs: {error}"))
    st.stop()

def _toggle_theme() -> None:
    st.session_state.theme = "light" if st.session_state.theme == "dark" else "dark"
    st.rerun()


def render_top_actions() -> None:
    """Bell, appearance toggle and profile menu, wired to real interactions."""
    items = ui.notification_items(analysis)
    unread = 0 if st.session_state.notifications_read else len(items)
    is_dark = st.session_state.theme == "dark"

    with st.container(key="topactions", horizontal=True, horizontal_alignment="right", gap="small"):
        with st.container(key="notify"):
            with st.popover("Notifications", icon=":material/notifications:", help="Notifications"):
                render(ui.notifications_html(items, st.session_state.notifications_read))
                if st.button(
                    "Mark all as read",
                    key="notif_mark_read",
                    icon=":material/done_all:",
                    width="stretch",
                    disabled=not unread,
                ):
                    st.session_state.notifications_read = True
                    st.rerun()
        with st.container(key="theme"):
            if st.button(
                "Theme",
                key="theme_toggle",
                icon=":material/light_mode:" if is_dark else ":material/dark_mode:",
                help="Switch to light theme" if is_dark else "Switch to dark theme",
            ):
                _toggle_theme()
        with st.container(key="account"):
            with st.popover("BM", help="Account"):
                render(ui.profile_html())
                if st.button(
                    "Account settings",
                    key="profile_settings",
                    icon=":material/settings:",
                    width="stretch",
                ):
                    st.session_state.page = "settings"
                    st.rerun()
                if st.button(
                    "Switch appearance",
                    key="profile_theme",
                    icon=":material/contrast:",
                    width="stretch",
                ):
                    _toggle_theme()

    if unread:
        render(
            "<style>.st-key-topactions .st-key-notify button::after{"
            f"content:'{min(unread, 99)}';}}</style>"
        )


page = st.session_state.page
placeholder = PAGE_META.get(page)
if placeholder:
    search_left, search_right = st.columns([1, 1.35], vertical_alignment="center")
    with search_left:
        with st.container(key="topbar"):
            query = st.text_input(
                "Search",
                placeholder=placeholder,
                label_visibility="collapsed",
                key=f"search_{page}",
            )
    with search_right:
        render_top_actions()
    query = query.strip()
else:
    render_top_actions()
    query = ""


def _go(target: str) -> None:
    st.session_state.page = target
    st.rerun()


def _default_column(columns: list[str]) -> int:
    preferred = {
        "message", "messages", "log", "logs", "log message", "log_message",
        "event", "text", "content", "details",
    }
    for index, name in enumerate(columns):
        if name.casefold() in preferred:
            return index
    return 0


def render_overview() -> None:
    render(ui.overview(analysis, query))
    if analysis.line_count == 0:
        left, middle, right = st.columns([1, 0.5, 1])
        with middle:
            if st.button("Open Log Upload", type="primary", width="stretch"):
                _go("upload")


def render_upload() -> None:
    load_error = st.session_state.pop("loghub_load_error", None)
    if load_error:
        st.error(f"Could not load the bundled LogHub benchmark: {load_error}")
    render(ui.page_head(
        "Log Upload",
        "Paste raw log lines or upload a dataset, then discover patterns. Everything runs locally in this session.",
    ))
    pending = ""
    pending_labels: tuple[str, ...] | None = None
    left, right = st.columns([1.55, 1], gap="medium")

    with left:
        with st.container(border=True):
            head_col, action_col = st.columns([1.5, 0.8], vertical_alignment="center")
            with head_col:
                render(ui.card_heading("Source logs", "One event per line, or a dataset with a message column."))
            with action_col:
                if st.button("✦  Use sample logs", key="load_sample", width="stretch"):
                    st.session_state.draft_text = SAMPLE_LOGS
                    st.session_state.log_text = SAMPLE_LOGS
                    st.session_state.ground_truth_labels = None
                    st.session_state.page = "overview"
                    st.rerun()

            source = st.radio(
                "Source",
                ["Paste log lines", "Upload a file"],
                horizontal=True,
                label_visibility="collapsed",
            )

            if source == "Paste log lines":
                pending = st.text_area(
                    "Log lines",
                    key="draft_text",
                    height=260,
                    label_visibility="collapsed",
                    placeholder="2025-03-08 10:42:11 ERROR PaymentService - Timeout connecting to 10.0.1.12",
                )
                if len(pending.encode("utf-8")) > MAX_INPUT_BYTES:
                    st.error("The local analysis limit is 10 MiB of input.")
            else:
                uploaded = st.file_uploader(
                    "Dataset or log file",
                    type=["csv", "json", "jsonl", "log", "txt"],
                    key="uploader",
                    label_visibility="collapsed",
                )
                if uploaded is not None:
                    extension = uploaded.name.rsplit(".", 1)[-1].casefold()
                    if uploaded.size > MAX_INPUT_BYTES:
                        st.error(
                            f"File is too large ({uploaded.size / (1024 * 1024):.1f} MiB). "
                            "The local analysis limit is 10 MiB."
                        )
                    else:
                        content = uploaded.getvalue()
                        if extension in {"log", "txt"}:
                            pending = content.decode("utf-8-sig", errors="replace")
                            render(ui.file_note(uploaded.name, len(pending.splitlines())))
                        else:
                            try:
                                dataset = read_dataset(uploaded.name, content)
                            except (
                                ValueError,
                                UnicodeDecodeError,
                                pd.errors.ParserError,
                                pd.errors.EmptyDataError,
                            ) as error:
                                st.error(f"Could not read {uploaded.name}: {error}")
                            else:
                                if dataset.empty or len(dataset.columns) == 0:
                                    st.error("This dataset has no rows or columns to analyze.")
                                else:
                                    columns = [str(column) for column in dataset.columns]
                                    picked = st.selectbox(
                                        "Column containing log messages",
                                        columns,
                                        index=_default_column(columns),
                                        key="message_column",
                                    )
                                    label_options = ["None"] + [
                                        column for column in columns if column != picked
                                    ]
                                    default_label = (
                                        label_options.index("EventTemplate")
                                        if "EventTemplate" in label_options
                                        else 0
                                    )
                                    selected_label = st.selectbox(
                                        "Reference template labels (optional)",
                                        label_options,
                                        index=default_label,
                                        key="reference_label_column",
                                        help="Select known pattern labels to calculate ARI and NMI scores.",
                                    )
                                    pending, pending_labels = extract_log_data(
                                        dataset,
                                        dataset.columns[columns.index(picked)],
                                        (
                                            dataset.columns[columns.index(selected_label)]
                                            if selected_label != "None"
                                            else None
                                        ),
                                    )
                                    render(ui.file_note(uploaded.name, len(dataset)))
                    if pending.strip():
                        preview = [line for line in pending.splitlines() if line.strip()][:3]
                        with st.expander("Preview the first events"):
                            st.code("\n".join(preview), language=None)

            render(ui.ready_note(len([line for line in pending.splitlines() if line.strip()])))

    with right:
        with st.container(border=True):
            render(ui.card_heading(
                "Model controls",
                "Similar messages cluster together based on character-level similarity.",
            ))
            similarity_value = st.slider(
                "Similarity threshold",
                min_value=0.35,
                max_value=0.95,
                value=float(st.session_state.similarity),
                step=0.01,
                help="Higher values keep clusters tight. Lower values group more varied messages.",
            )
            st.session_state.similarity = similarity_value
            min_samples_value = st.slider(
                "Minimum events per pattern",
                min_value=2,
                max_value=10,
                value=int(st.session_state.min_samples),
                help="Patterns below this size are reported as rare events.",
            )
            st.session_state.min_samples = min_samples_value
            render(ui.hint(
                "Higher similarity keeps clusters strict. Lines that match no cluster are reported as rare."
            ))
            run = st.button(
                "✳  Discover patterns",
                type="primary",
                width="stretch",
                disabled=(
                    not pending.strip()
                    or len(pending.encode("utf-8")) > MAX_INPUT_BYTES
                ),
            )
            render(ui.hint(
                "Local limits: 10 MiB of input and 2,000 distinct normalized patterns. "
                "Processing stays in this browser session."
            ))

        with st.container(border=True):
            render(ui.card_heading("Sample data", "Try the built-in sample or labeled LogHub Linux benchmark."))
            st.button(
                "Load LogHub Linux 2k benchmark",
                key="load_loghub",
                width="stretch",
                on_click=_load_loghub_benchmark_into_session,
            )
            st.download_button(
                "↓  Download sample CSV",
                data=SAMPLE_DATASET_CSV,
                file_name="logcluster-sample.csv",
                mime="text/csv",
                width="stretch",
            )

    if run and pending.strip():
        if len(pending.encode("utf-8")) > MAX_INPUT_BYTES:
            st.error("The local analysis limit is 10 MiB of input.")
            return
        st.session_state.log_text = pending.strip()
        st.session_state.ground_truth_labels = pending_labels
        st.session_state.page = "overview"
        st.rerun()


def render_explorer() -> None:
    render(ui.page_head(
        "Log Explorer",
        "Search every discovered template, its example, and its share of traffic.",
    ))
    if analysis.line_count == 0:
        render(ui.empty_state("No patterns to explore", "Load logs to build the pattern table."))
        return

    selected = [
        pattern for pattern in analysis.patterns
        if not query
        or query in pattern.template.casefold()
        or query in pattern.example.casefold()
    ]
    if not selected:
        render(ui.empty_state("No matching patterns", "Try a different search term."))
        return

    table = pd.DataFrame([
        {
            "ID": pattern.pattern_id,
            "Pattern": pattern.template,
            "Example": pattern.example,
            "Count": pattern.count,
            "Share": round(pattern.share, 1),
            "Type": pattern.category,
        }
        for pattern in selected
    ])
    st.dataframe(
        table,
        column_config={
            "ID": st.column_config.NumberColumn("ID", width="small"),
            "Pattern": st.column_config.TextColumn("Pattern", width="large"),
            "Example": st.column_config.TextColumn("Example", width="large"),
            "Count": st.column_config.NumberColumn("Count", width="small"),
            "Share": st.column_config.ProgressColumn(
                "Share",
                help="Percentage of all input log lines matching this pattern.",
                min_value=0,
                max_value=100,
                format="%.1f%%",
            ),
            "Type": st.column_config.TextColumn("Type", width="small"),
        },
        hide_index=True,
        width="stretch",
    )
    render(ui.hint(f"Showing {len(selected):,} of {len(analysis.patterns):,} patterns."))
    st.download_button(
        "↓  Export patterns as CSV",
        data=table.to_csv(index=False),
        file_name="logcluster-patterns.csv",
        mime="text/csv",
    )


def render_clusters() -> None:
    recurring = [
        pattern for pattern in analysis.repeated_patterns
        if not query
        or query in pattern.template.casefold()
        or query in pattern.example.casefold()
    ]
    render(ui.page_head(
        "Clusters",
        f"{len(analysis.repeated_patterns)} recurring pattern groups across {analysis.line_count:,} log lines.",
    ))
    if not analysis.line_count:
        render(ui.empty_state(
            "No clusters yet",
            "Load logs to discover recurring message shapes.",
            "Use Log Upload in the sidebar.",
        ))
        return
    render(ui.pattern_grid(recurring[:30], analysis.line_count))
    if len(recurring) > 30:
        render(ui.hint(f"Showing the 30 largest of {len(recurring):,} matching clusters."))


def render_rare() -> None:
    rare = [
        pattern for pattern in analysis.rare_patterns
        if not query
        or query in pattern.template.casefold()
        or query in pattern.example.casefold()
    ]
    render(ui.page_head(
        "Rare Patterns",
        f"Patterns with fewer than {analysis.min_samples} matching events.",
    ))
    if not analysis.line_count:
        render(ui.empty_state("Nothing to review", "Load logs to surface rare patterns."))
        return
    render(ui.rare_list(rare, analysis.min_samples))


def render_analytics() -> None:
    render(ui.page_head(
        "Analytics",
        "Volume, severity, and cluster distribution for the current analysis.",
    ))
    if not analysis.line_count:
        render(ui.empty_state("No data to chart", "Load logs to build the analytics view."))
        return
    render(ui.kpi_grid(analysis))
    render(ui.analytics_body(analysis))


def render_evaluation() -> None:
    render(ui.page_head(
        "Model Evaluation",
        "Review repeated-pattern coverage and compare with reference labels when available.",
    ))
    if not analysis.line_count:
        render(ui.empty_state("No evaluation yet", "Load logs to measure coverage and cluster quality."))
        return
    render(ui.kpi_grid(analysis))
    render(ui.evaluation_body(analysis))


def render_settings() -> None:
    render(ui.page_head("Settings", "Tune the clustering model and manage this session's data."))
    left, right = st.columns(2, gap="medium")

    with left:
        with st.container(border=True):
            render(ui.card_heading(
                "Clustering model",
                "Applied to every analysis in this session.",
            ))
            if st.button("↺  Restore defaults", key="reset_model"):
                st.session_state.similarity = 0.68
                st.session_state.min_samples = 2
                st.rerun()
            similarity_value = st.slider(
                "Similarity threshold",
                min_value=0.35,
                max_value=0.95,
                value=float(st.session_state.similarity),
                step=0.01,
            )
            st.session_state.similarity = similarity_value
            min_samples_value = st.slider(
                "Minimum events per pattern",
                min_value=2,
                max_value=10,
                value=int(st.session_state.min_samples),
            )
            st.session_state.min_samples = min_samples_value
            render(ui.hint(
                "The similarity threshold maps to DBSCAN's cosine distance. Lower it to merge "
                "more varied messages into the same cluster."
            ))

    with right:
        with st.container(border=True):
            render(ui.card_heading(
                "Session data",
                "Logs and results live only inside this Streamlit session.",
            ))
            render(ui.session_summary(analysis))
            if st.button("Load built-in sample logs", key="settings_sample", width="stretch"):
                st.session_state.log_text = SAMPLE_LOGS
                st.session_state.draft_text = SAMPLE_LOGS
                st.session_state.ground_truth_labels = None
                st.session_state.page = "overview"
                st.rerun()
            if st.button("Clear loaded logs", key="clear_logs", width="stretch", disabled=analysis.line_count == 0):
                st.session_state.log_text = ""
                st.session_state.draft_text = ""
                st.session_state.ground_truth_labels = None
                st.rerun()
            st.download_button(
                "↓  Download sample CSV",
                data=SAMPLE_DATASET_CSV,
                file_name="logcluster-sample.csv",
                mime="text/csv",
                width="stretch",
            )


if page == "upload":
    render_upload()
elif page == "explorer":
    render_explorer()
elif page == "clusters":
    render_clusters()
elif page == "rare":
    render_rare()
elif page == "analytics":
    render_analytics()
elif page == "evaluation":
    render_evaluation()
elif page == "settings":
    render_settings()
else:
    render_overview()
