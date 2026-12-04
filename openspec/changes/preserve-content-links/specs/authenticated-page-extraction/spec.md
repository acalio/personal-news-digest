# Spec Delta

## MODIFIED Requirements

### Requirement: Single URL to markdown
The system SHALL accept one URL and return the page's main content as markdown, excluding navigation and boilerplate while preserving links (`<a href>`) within the extracted content as markdown links `[text](url)`.

#### Scenario: Protected article fetched
- **GIVEN** a valid session for the URL's site
- **WHEN** the user requests a protected article URL
- **THEN** the system returns the article title and body as markdown

#### Scenario: Links preserved in article body
- **WHEN** the extracted article content contains inline links, standalone links, or link lists
- **THEN** the returned markdown preserves those links as `[text](url)` without pruning `<a href>` elements

#### Scenario: Unconfigured site
- **WHEN** the URL's site has no login configuration
- **THEN** the system fetches it without authentication and says so
