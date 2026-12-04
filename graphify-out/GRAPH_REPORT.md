# Graph Report - personal_news_digest  (2026-11-30)

## Corpus Check
- Corpus is ~30,049 words - fits in a single context window. You may not need a graph.

## Summary
- 379 nodes · 523 edges · 28 communities (15 shown, 13 thin omitted)
- Extraction: 83% EXTRACTED · 17% INFERRED · 0% AMBIGUOUS · INFERRED: 87 edges (avg confidence: 0.92)
- Token cost: 0 input · 0 output

## Community Hubs (Navigation)
- CLI & Crawl4AI Runtime
- Agent & Gmail Modules
- Gog OAuth & GPG
- Authentication & Packaging
- Digest Pipeline Design
- C4A Capabilities & Specs
- Agent Login Tests
- Sexual Health Research
- Digest Architecture Decisions
- Gmail Fetch & Markdown
- CLI Outcomes & Configuration
- LLM Login Strategy
- Outcome Classification Tests
- Credential & Session Safety
- Digest Storage & Dedupe
- Agent Login CLI
- Auth Spike & Reproducibility
- Session Reuse Pipeline
- Gmail Fetch CLI
- Manual DataDome Login
- OpenSpec Workflow
- Digest Entry Content
- C4A Package

## God Nodes (most connected - your core abstractions)
1. `ConfigError` - 21 edges
2. `The rich world's sexual recession is getting worse` - 21 edges
3. `login()` - 12 edges
4. `fetch()` - 12 edges
5. `load_sites()` - 10 edges
6. `classify()` - 9 edges
7. `Digest pipeline exploration` - 9 edges
8. `gmail_fetch()` - 8 edges
9. `login()` - 8 edges
10. `fetch()` - 8 edges

## Surprising Connections (you probably didn't know these)
- `Scripted login, session persistence and expiry recovery` --conceptually_related_to--> `Per-site Playwright storage_state`  [INFERRED]
  openspec/specs/site-login-session/spec.md → FINDINGS.md
- `test_missing_key()` --uses--> `ConfigError`  [INFERRED]
  tests/test_agent.py → src/c4a/sites.py
- `test_gog_error()` --uses--> `ConfigError`  [INFERRED]
  tests/test_gmail.py → src/c4a/sites.py
- `test_gog_missing()` --uses--> `ConfigError`  [INFERRED]
  tests/test_gmail.py → src/c4a/sites.py
- `test_pass_entry_missing()` --uses--> `ConfigError`  [INFERRED]
  tests/test_gmail.py → src/c4a/sites.py

## Import Cycles
- None detected.

## Hyperedges (group relationships)
- **Agent login flow** — openspec_changes_archive_2026_11_25_agent_login_design_selector_free_login, openspec_changes_archive_2026_11_25_agent_login_design_credential_placeholder_substitution, openspec_changes_archive_2026_11_25_agent_login_design_persistent_context_agent_execution, openspec_changes_archive_2026_11_25_agent_login_design_deterministic_login_success, openspec_changes_archive_2026_11_25_agent_login_design_bounded_agent_run, openspec_changes_archive_2026_11_25_agent_login_design_scripted_to_agent_fallback [EXTRACTED 1.00]
- **Crawl4AI authenticated session lifecycle** — openspec_changes_archive_2026_11_25_crawl4ai_auth_spike_design_storage_state_per_site, openspec_changes_archive_2026_11_25_crawl4ai_auth_spike_design_page_indicator_session_check, openspec_changes_archive_2026_11_25_crawl4ai_auth_spike_design_single_relogin_limit, openspec_changes_archive_2026_11_25_crawl4ai_auth_spike_design_blocked_marker_detection, openspec_changes_archive_2026_11_25_crawl4ai_auth_spike_design_economist_strategy_ladder [EXTRACTED 1.00]
- **Gmail fetch pipeline** — openspec_changes_archive_2026_11_27_gmail_fetch_design_gog_subprocess_integration, openspec_changes_archive_2026_11_27_gmail_fetch_design_gmail_unread_inbox_query, openspec_changes_archive_2026_11_27_gmail_fetch_design_gmail_message_detail_retrieval, openspec_changes_archive_2026_11_27_gmail_fetch_design_email_markdown_format, openspec_changes_archive_2026_11_27_gmail_fetch_design_gog_keyring_password_resolution [EXTRACTED 1.00]
- **Digest discovery, acquisition, storage, triage and notification flow** — openspec_changes_digest_pipeline_proposal_pipeline_flow, openspec_changes_digest_pipeline_design_gmail_link_discovery, openspec_changes_digest_pipeline_design_per_site_batching, openspec_changes_digest_pipeline_design_file_storage, openspec_changes_digest_pipeline_design_two_axis_triage, openspec_changes_digest_pipeline_design_gog_send [EXTRACTED 1.00]
- **GPG passphrase to Google API credential chain** — research_notes_autenticazione_gog_pass_e_gpg_gpg_shell_secret_chain, research_notes_autenticazione_gog_pass_e_gpg_pass_init_insert_show, research_notes_autenticazione_gog_pass_e_gpg_gog_oauth_keyring_password, research_notes_autenticazione_gog_pass_e_gpg_gog_oauth_access_refresh_tokens [EXTRACTED 1.00]
- **Economist DataDome manual login and headless reuse flow** — findings_economist_datadome_block, findings_manual_headed_captcha, findings_storage_state, agents_datadome_manual_login [EXTRACTED 1.00]

## Communities (28 total, 13 thin omitted)

### Community 0 - "CLI & Crawl4AI Runtime"
Cohesion: 0.09
Nodes (18): _die(), fetch(), gmail_fetch(), login(), main(), creds(), fetch(), _get() (+10 more)

### Community 1 - "Agent & Gmail Modules"
Cohesion: 0.08
Nodes (18): AgentConfigError, config(), run(), fetch_unread(), _gog_env(), _run(), ConfigError, _parse() (+10 more)

### Community 2 - "Gog OAuth & GPG"
Cohesion: 0.07
Nodes (11): Refresh token and short-lived access token, Six distinct gog authentication objects, gog CLI OAuth architecture, gog quickstart, paths and security documentation, Google OAuth 2.0 for Desktop Apps documentation, GOG_KEYRING_PASSWORD local keyring secret, GnuPG OpenPGP implementation, GNU Privacy Handbook and GnuPG manuals (+3 more)

### Community 3 - "Authentication & Packaging"
Cohesion: 0.08
Nodes (11): site-login-session capability, site-login-session capability, Manual login fallback requirement, Scripted login per site requirement, Session persistence requirement, Hacker News login hook implementation, core.py extraction, sites.py implementation (+3 more)

### Community 4 - "Digest Pipeline Design"
Cohesion: 0.09
Nodes (13): New flat digest modules, Digest capability set, Digest pipeline proposal, Separate digest.toml configuration, c4a digest command with repeatable --url, Digest email through gog, Threshold selection and top-N ranking, Gmail emails as link signals (+5 more)

### Community 5 - "C4A Capabilities & Specs"
Cohesion: 0.08
Nodes (16): c4a authenticated URL-to-markdown CLI, core.py login, fetch and classify module, Crawl4AI 0.9.6, gmail.py Gmail-to-markdown module, sites.py and sites.toml configuration, ~/.c4a persistent state directory, digest.toml configuration, Foundations and digest configuration tasks (+8 more)

### Community 6 - "Agent Login Tests"
Cohesion: 0.11
Nodes (12): client(), Page, run(), test_done_without_indicator_fails(), test_missing_key(), test_placeholders_substituted_and_password_never_sent(), test_site_without_selectors_parses(), test_step_cap_and_indicator_decides() (+4 more)

### Community 7 - "Sexual Health Research"
Cohesion: 0.12
Nodes (19): The rich world's sexual recession is getting worse, Brad Wilcox, Claudia Schmiedeberg, Daniel Cox, The Economist, Erectile disjuncture and unwanted sex, FINSEX and CZECHSEX surveys, Gen Z sexual abstention (+11 more)

### Community 8 - "Digest Architecture Decisions"
Cohesion: 0.10
Nodes (8): Crawl4AI authentication spike, Digest pipeline exploration, The Economist DataDome block, Per-site Playwright storage_state, Typed gmail and url ledger keys, Explicit Gmail account and discovery-oriented access, Structured triage output and fixed rubric, Hacker News and Economist spike coverage

### Community 9 - "Gmail Fetch & Markdown"
Cohesion: 0.13
Nodes (12): authenticated-page-extraction capability, Single URL to markdown requirement, gmail-fetch capability, Email markdown format requirement, gog binary prerequisite requirement, gog keyring password requirement, Read-only operation requirement, Unread email retrieval requirement (+4 more)

### Community 10 - "CLI Outcomes & Configuration"
Cohesion: 0.12
Nodes (14): cli-interface capability, blocked outcome, empty outcome, Explicit failure outcomes requirement, logged_out_or_paywalled outcome, Outcome classification tests, cli-interface capability, site-configuration capability (+6 more)

### Community 11 - "LLM Login Strategy"
Cohesion: 0.18
Nodes (5): Agent-driven login requirement, Agent LLM configuration requirement, Agent login core implementation, The Economist Cloudflare challenge, The Economist rung-c success

### Community 12 - "Outcome Classification Tests"
Cohesion: 0.38
Nodes (8): classify(), r(), test_blocked_marker(), test_blocked_status(), test_empty(), test_ok(), test_paywall(), test_unconfigured_ok()

### Community 13 - "Credential & Session Safety"
Cohesion: 0.20
Nodes (5): Bounded agent run requirement, Credential isolation requirement, Agent login test suite, Expired session recovery requirement, Expiry recovery verification

### Community 16 - "Agent Login CLI"
Cohesion: 0.67
Nodes (3): c4a login --agent, Login command with --agent, Agent login CLI implementation

## Knowledge Gaps
- **54 isolated node(s):** `c4a`, `DataDome manual-login boundary`, `c4a login --agent`, `site-login-session capability`, `cli-interface capability` (+49 more)
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 146 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **13 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `Per-site Playwright storage_state` connect `Digest Architecture Decisions` to `C4A Capabilities & Specs`?**
  _High betweenness centrality (0.024) - this node is a cross-community bridge._
- **Are the 10 inferred relationships involving `ConfigError` (e.g. with `fetch()` and `gmail_fetch()`) actually correct?**
  _`ConfigError` has 10 INFERRED edges - model-reasoned connections that need verification._
- **What connects `c4a`, `DataDome manual-login boundary`, `c4a login --agent` to the rest of the system?**
  _54 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `CLI & Crawl4AI Runtime` be split into smaller, more focused modules?**
  _Cohesion score 0.08527131782945736 - nodes in this community are weakly interconnected._
- **Why does `D11 two-axis triage, rubric and mandatory profile` connect `Digest Pipeline Design` to `Digest Architecture Decisions`, `C4A Capabilities & Specs`?**
  _High betweenness centrality (0.023) - this node is a cross-community bridge._
- **Are the 2 inferred relationships involving `fetch()` (e.g. with `Outcome` and `ConfigError`) actually correct?**
  _`fetch()` has 2 INFERRED edges - model-reasoned connections that need verification._
- **Should `Agent & Gmail Modules` be split into smaller, more focused modules?**
  _Cohesion score 0.07781649245063879 - nodes in this community are weakly interconnected._