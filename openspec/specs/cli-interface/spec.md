# cli-interface Specification

## Purpose

Defines the `c4a` command line through which a user logs in to a site and fetches a page as markdown, including its options, output streams, and exit codes.

## Requirements

### Requirement: Login command
The system SHALL provide `c4a login <site>` with optional `--manual`, `--warm <url>` and `--agent` options. It SHALL exit 0 and print "login ok" on success, and exit 1 and print "login FAILED" otherwise.

#### Scenario: Scripted login
- **WHEN** the user runs `c4a login hn` with credentials set
- **THEN** the system logs in, saves the session, prints "login ok", and exits 0

#### Scenario: Manual login with warm-up URL
- **WHEN** the user runs `c4a login economist --manual --warm <url>`
- **THEN** the system opens a visible browser, waits for the human login and any captcha on the warm-up URL, and saves the session

#### Scenario: Unknown site
- **WHEN** the user runs `c4a login nosuchsite`
- **THEN** the system exits 1 with a message naming the configured sites

#### Scenario: Agent login
- **WHEN** the user runs `c4a login economist --agent` with credentials and `OPENROUTER_API_KEY` set
- **THEN** the system logs in through the LLM agent, saves the session, prints "login ok", and exits 0

### Requirement: Fetch command
The system SHALL provide `c4a fetch <url>`. It SHALL print the markdown to stdout and the outcome label in square brackets to stderr, and exit 0 only when the outcome is `ok`.

#### Scenario: Successful fetch
- **WHEN** the user runs `c4a fetch <url>` and the page is extracted
- **THEN** stdout holds the markdown, stderr shows `[ok]`, and the exit code is 0

#### Scenario: Non-ok outcome
- **WHEN** the outcome is blocked, logged out or paywalled, empty, failed, or login failed
- **THEN** stderr shows that outcome label in brackets and the exit code is 1

### Requirement: Missing credentials message
The system SHALL report missing environment variables as a one-line error naming them, without a Python traceback, and exit 1 before launching any browser.

#### Scenario: Missing env vars
- **WHEN** the user runs `c4a login hn` without `HN_USER` or `HN_PASS`
- **THEN** the system prints `missing env vars: HN_USER, HN_PASS`, shows no traceback, and exits 1

### Requirement: Built-in help
The system SHALL show usage for every command and option through `--help`.

#### Scenario: Help output
- **WHEN** the user runs `c4a --help` or `c4a login --help`
- **THEN** the system lists the commands or options with a short description and exits 0
