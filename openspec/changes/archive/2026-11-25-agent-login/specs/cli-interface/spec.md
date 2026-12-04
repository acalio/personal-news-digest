## MODIFIED Requirements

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
