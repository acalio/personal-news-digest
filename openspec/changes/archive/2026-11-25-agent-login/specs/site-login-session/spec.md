## ADDED Requirements

### Requirement: Agent-driven login
The system SHALL support logging in by letting an LLM agent operate the site's login page, using the same credentials from the environment, and SHALL confirm success only through the site's configured logged-in indicator.

#### Scenario: Agent login succeeds
- **WHEN** the user requests agent login and the agent completes the login form
- **THEN** the system verifies the logged-in indicator, saves the session, and reports success

#### Scenario: Agent claims success but indicator absent
- **WHEN** the agent reports done but the logged-in indicator is missing
- **THEN** the system reports a login failure and does not save a session

#### Scenario: Fallback from scripted login
- **WHEN** scripted login fails, or the site has no configured selectors
- **THEN** the system retries once with agent login

### Requirement: Credential isolation from the LLM
The system SHALL NOT include the username or password in any prompt, log, or output sent to or from the LLM; the agent SHALL refer to credentials by placeholder and the system SHALL substitute real values only inside the browser.

#### Scenario: Password never in prompt
- **WHEN** agent login runs
- **THEN** no request to the LLM provider contains the password value

### Requirement: Bounded agent run
The system SHALL stop agent login after a maximum number of steps or a timeout and report a login failure.

#### Scenario: Step cap reached
- **WHEN** the agent exceeds the step cap without reaching the logged-in indicator
- **THEN** the system stops, reports a login failure, and does not save a session

### Requirement: Agent LLM configuration
The system SHALL read the OpenRouter key from `OPENROUTER_API_KEY` and the model from `C4A_AGENT_MODEL`, defaulting to `google/gemini-2.5-flash`, and SHALL fail before any browser action if the key is missing.

#### Scenario: Missing key
- **WHEN** agent login is requested and `OPENROUTER_API_KEY` is unset
- **THEN** the system fails naming the variable, before launching a browser
