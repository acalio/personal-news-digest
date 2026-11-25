# authenticated-page-extraction Specification

## Purpose

Returns the main readable text of one user-supplied URL as markdown, using an authenticated session, and reports clearly when extraction was not possible.

## Requirements

### Requirement: Single URL to markdown
The system SHALL accept one URL and return the page's main content as markdown, excluding navigation and boilerplate.

#### Scenario: Protected article fetched
- **GIVEN** a valid session for the URL's site
- **WHEN** the user requests a protected article URL
- **THEN** the system returns the article title and body as markdown

#### Scenario: Unconfigured site
- **WHEN** the URL's site has no login configuration
- **THEN** the system fetches it without authentication and says so

### Requirement: Explicit failure outcomes
The system SHALL distinguish and report these outcomes instead of returning misleading content: blocked by anti-bot challenge, logged out or paywalled, and empty content.

#### Scenario: Anti-bot challenge
- **WHEN** the response is a challenge page or a 403 with a challenge marker
- **THEN** the system reports "blocked" and returns no article text

#### Scenario: Paywall visible despite session
- **WHEN** the extracted content is a paywall or login prompt
- **THEN** the system reports "logged out or paywalled"

#### Scenario: Empty extraction
- **WHEN** extraction yields no meaningful text
- **THEN** the system reports "empty" and does not return an empty success

### Requirement: Spike target coverage
The spike SHALL be exercised against Hacker News (form login, expected to succeed) and The Economist (subscription, single article, feasibility), and SHALL record the outcome for each.

#### Scenario: Hacker News authenticated page
- **WHEN** the user fetches a Hacker News page that shows the logged-in username
- **THEN** the returned markdown includes that username and no login prompt

#### Scenario: The Economist outcome recorded
- **WHEN** the user fetches an Economist article with a valid subscription session
- **THEN** the run records one of: full text extracted, blocked, or paywalled, with the evidence observed
