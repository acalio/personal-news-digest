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
