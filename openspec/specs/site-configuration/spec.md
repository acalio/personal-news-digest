# site-configuration Specification

## Purpose

Lets the user declare which sites support login, and how to log in to each, in a plain `sites.toml` file, so adding or adjusting a site needs no code change.

## Requirements

### Requirement: Sites declared in TOML
The system SHALL read supported sites from a `sites.toml` file. Each site entry SHALL provide the host, login URL, form selectors, logged-in proof (page text or cookie name), and credential environment variable names. It MAY provide a paywall marker and CSS selectors to drop.

#### Scenario: Shipped defaults
- **WHEN** no user file exists
- **THEN** Hacker News and The Economist are available, with the same behavior as before this change

#### Scenario: Add a site without code
- **WHEN** the user adds a valid entry to `sites.toml`
- **THEN** `c4a login <new-site>` and `c4a fetch <url-on-that-host>` use it

### Requirement: User override location
The system SHALL load `~/.c4a/sites.toml` when it exists and otherwise the default file shipped with the tool. A user entry SHALL replace a shipped entry with the same name.

#### Scenario: Override a shipped site
- **GIVEN** `~/.c4a/sites.toml` defines `hn` with a different login URL
- **WHEN** the user runs `c4a login hn`
- **THEN** the system uses the user's definition

### Requirement: Invalid configuration fails clearly
The system SHALL reject a site entry that lacks a required field with a message naming the site and the field, and SHALL do so before launching any browser.

#### Scenario: Missing field
- **WHEN** a site entry has no `login_url`
- **THEN** the system exits 1 with a message such as `site 'x': missing login_url` and starts no browser
