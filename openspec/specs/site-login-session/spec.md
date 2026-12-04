# site-login-session Specification

## Purpose

Lets the tool authenticate to a website with ordinary username/password credentials once, keep that login across runs, and recover when the session expires, so later fetches run unattended on the user's behalf.

## Requirements

### Requirement: Scripted login per site
The system SHALL log in to a configured site using username and password read from the environment, and SHALL confirm success by checking a site-specific logged-in indicator.

#### Scenario: Successful login
- **WHEN** valid credentials are present and no saved session exists for the site
- **THEN** the system logs in, verifies the logged-in indicator, and reports success

#### Scenario: Bad credentials
- **WHEN** the site rejects the credentials
- **THEN** the system reports a login failure and does not save a session

#### Scenario: Missing credentials
- **WHEN** the required environment variables are not set
- **THEN** the system fails before any browser action and names the missing variables

### Requirement: Session persistence
The system SHALL save the authenticated browser session to a local per-site file after login and SHALL reuse it on later runs without logging in again.

#### Scenario: Reuse saved session
- **GIVEN** a valid saved session for the site
- **WHEN** a later run fetches a protected page
- **THEN** the page loads as logged in and no login form is submitted

#### Scenario: Session file protection
- **WHEN** the system writes a session file
- **THEN** the file is readable only by the current user and is excluded from version control

### Requirement: Expired session recovery
The system SHALL detect an expired or invalid session and SHALL perform one automatic re-login followed by one retry of the original request.

#### Scenario: Session expired
- **GIVEN** a saved session the site no longer accepts
- **WHEN** a fetch lands on the login page or lacks the logged-in indicator
- **THEN** the system re-logs in once, saves the new session, and retries the fetch

#### Scenario: Re-login fails
- **WHEN** the automatic re-login also fails
- **THEN** the system stops, reports the failure, and does not retry again

### Requirement: Manual login fallback
The system SHALL support a headed browser mode where the user logs in by hand and the resulting session is saved for later unattended reuse.

#### Scenario: Manual login saves session
- **WHEN** the user runs the manual login mode and completes login in the visible browser
- **THEN** the system saves the session and later headless fetches reuse it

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
