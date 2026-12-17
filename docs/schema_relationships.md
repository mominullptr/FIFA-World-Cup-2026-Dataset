# FIFA World Cup 2026 Dataset — Schema & Table Relationships

This document outlines the relational database schema, primary/foreign keys, and table relationships for the **FIFA World Cup 2026 Dataset**. It is designed to assist data analysts, database administrators, and developers in modeling the dataset in **Power BI**, **SQL Server**, **PostgreSQL**, or other relational database engines.

---

## 📊 Entity-Relationship Diagram (ERD)

Below is the conceptual entity-relationship model of the normalized tables:

```mermaid
erDiagram
    TEAMS {
        int team_id PK
        string team_name
        string fifa_code
        string group_letter
        string confederation
        int fifa_ranking_pre_tournament
        int elo_rating
        string manager_name
    }
    VENUES {
        int venue_id PK
        string stadium_name
        string city
        string country
        int capacity
        float latitude
        float longitude
        int elevation_meters
    }
    TOURNAMENT_STAGES {
        int stage_id PK
        string stage_name
        bool is_knockout
    }
    REFEREES {
        int referee_id PK
        string name
        string country
        float avg_cards_per_game
    }
    MATCHES {
        int match_id PK
        string date
        string kickoff_time_utc
        int stage_id FK
        int venue_id FK
        int home_team_id FK
        int away_team_id FK
        int home_score
        int away_score
        string status
        float home_xg
        float away_xg
        int referee_id FK
    }
    SQUADS_AND_PLAYERS {
        int player_id PK
        int team_id FK
        string player_name
        string position
        string club_team
        int market_value_eur
        int caps
        string date_of_birth
        int height_cm
        int goals
    }
    MATCH_EVENTS {
        int event_id PK
        int match_id FK
        int minute
        string event_type
        int team_id FK
        int player_id FK
    }
    MATCH_LINEUPS {
        int lineup_id PK
        int match_id FK
        int player_id FK
        int team_id FK
        int is_starting_xi
        string tactical_position
        int minutes_played
    }
    MATCH_TEAM_STATS {
        int match_id FK
        int team_id FK
        int possession_pct
        int total_shots
        int shots_on_target
        int corners
        int fouls
        int offsides
        int saves
    }
    PLAYER_STATS {
        int player_id PK, FK
        string player_name
        int team_id FK
        int matches_played
        int matches_started
        int minutes_played
        int goals
        int assists
        int yellow_cards
        int red_cards
        int penalty_scored
        int own_goals
        int saves
        int goals_conceded
        int clean_sheets
    }

    TEAMS ||--o{ MATCHES : "home_team / away_team"
    TEAMS ||--o{ SQUADS_AND_PLAYERS : "has_roster"
    TEAMS ||--o{ MATCH_LINEUPS : "lineup_team"
    TEAMS ||--o{ MATCH_TEAM_STATS : "team_stats"
    TEAMS ||--o{ PLAYER_STATS : "player_team"
    
    VENUES ||--o{ MATCHES : "hosts_match"
    TOURNAMENT_STAGES ||--o{ MATCHES : "occurs_during"
    REFEREES ||--o{ MATCHES : "officiated_by"
    
    MATCHES ||--o{ MATCH_EVENTS : "contains"
    MATCHES ||--o{ MATCH_LINEUPS : "has_lineups"
    MATCHES ||--o{ MATCH_TEAM_STATS : "has_team_stats"
    
    SQUADS_AND_PLAYERS ||--o{ MATCH_EVENTS : "participates_in"
    SQUADS_AND_PLAYERS ||--o{ MATCH_LINEUPS : "included_in"
    SQUADS_AND_PLAYERS ||--|| PLAYER_STATS : "has_cumulative"
```

---

## 🔑 Primary and Foreign Key Schema Reference

### 1. `teams.csv`
* **Primary Key**: `team_id`
* **Relationships**:
  * One-to-Many with `matches.csv` (on `home_team_id` and `away_team_id`)
  * One-to-Many with `squads_and_players.csv` (on `team_id`)
  * One-to-Many with `match_lineups.csv` (on `team_id`)
  * One-to-Many with `match_team_stats.csv` (on `team_id`)

### 2. `venues.csv`
* **Primary Key**: `venue_id`
* **Relationships**:
  * One-to-Many with `matches.csv` (on `venue_id`)

### 3. `tournament_stages.csv`
* **Primary Key**: `stage_id`
* **Relationships**:
  * One-to-Many with `matches.csv` (on `stage_id`)

### 4. `referees.csv`
* **Primary Key**: `referee_id`
* **Relationships**:
  * One-to-Many with `matches.csv` (on `referee_id`)

### 5. `matches.csv`
* **Primary Key**: `match_id`
* **Foreign Keys**:
  * `stage_id` $\rightarrow$ `tournament_stages.stage_id`
  * `venue_id` $\rightarrow$ `venues.venue_id`
  * `home_team_id` $\rightarrow$ `teams.team_id`
  * `away_team_id` $\rightarrow$ `teams.team_id`
  * `referee_id` $\rightarrow$ `referees.referee_id`
* **Relationships**:
  * One-to-Many with `match_events.csv` (on `match_id`)
  * One-to-Many with `match_lineups.csv` (on `match_id`)
  * One-to-Many with `match_team_stats.csv` (on `match_id`)

### 6. `squads_and_players.csv`
* **Primary Key**: `player_id`
* **Foreign Keys**:
  * `team_id` $\rightarrow$ `teams.team_id`
* **Relationships**:
  * One-to-Many with `match_events.csv` (on `player_id`)
  * One-to-Many with `match_lineups.csv` (on `player_id`)
  * One-to-One with `player_stats.csv` (on `player_id`)

### 7. `match_events.csv`
* **Primary Key**: `event_id`
* **Foreign Keys**:
  * `match_id` $\rightarrow$ `matches.match_id`
  * `team_id` $\rightarrow$ `teams.team_id` (Player's squad team; for `Own Goal` events, `team_id` represents the player's team that conceded the own goal)
  * `player_id` $\rightarrow$ `squads_and_players.player_id`
* **Event Types**: `Goal` (294), `Own Goal` (14), `Assist` (224), `Yellow Card` (268), `Second Yellow Card` (2), `Red Card` (13), `VAR Review` (37), `Penalty Shootout Goal` (25), `Penalty Shootout Miss` (15) — totaling 892 chronological events. Note that `team_id` and `player_id` are nullable (`NULL` in SQLite) specifically on `VAR Review` events where official FIFA Timeline Type 71 records leave team/player unassigned.

---

## 📈 Analytical SQLite Views (`sqlite_fifa_world_cup_2026.db`)

1. **`vw_match_summaries`**: Denormalized view joining `matches`, `tournament_stages`, `venues`, `teams`, and `referees` for single-table match summary queries.
2. **`vw_team_goal_summary`**: Comprehensive team goal accounting view reconciling player goals (294 total), opponent own goals (14 total), total goals scored (308 total matching `matches.csv`), total goals conceded, and goal difference for all 48 national teams.

### 8. `match_lineups.csv`
* **Primary Key**: `lineup_id`
* **Foreign Keys**:
  * `match_id` $\rightarrow$ `matches.match_id`
  * `player_id` $\rightarrow$ `squads_and_players.player_id`
  * `team_id` $\rightarrow$ `teams.team_id`

### 9. `match_team_stats.csv`
* **Composite Primary Key / Foreign Keys**:
  * `match_id` $\rightarrow$ `matches.match_id`
  * `team_id` $\rightarrow$ `teams.team_id`
* *Note: Each match contains exactly 2 rows in this table (one row for the home team's stats, and one for the away team's stats). In `v2.0`, this table includes exact event and lineup aggregations (`goals`, `own_goals`, `goals_for`, `goals_against`, `assists`, `yellow_cards`, `red_cards`, `minutes_played`) enforcing strict 3-way mathematical parity with `match_events.csv` and `player_stats.csv`.*

### 10. `player_stats.csv`
* **Primary / Foreign Key**: `player_id` $\rightarrow$ `squads_and_players.player_id` (One-to-One relationship)
* **Foreign Keys**:
  * `team_id` $\rightarrow$ `teams.team_id`

---

## ⚡ Power BI & SQL Server Modeling Integration Guide

When importing this dataset into **Power BI** or building a relational database schema in **SQL Server**, pay close attention to the following details to avoid relationship ambiguity, circular dependencies, or incorrect cardinality:

### **1. Resolving the `matches` to `match_lineups` Relationship**
* **Relationship**: `matches.match_id` (1) $\rightarrow$ `match_lineups.match_id` (Many)
* **Explanation**: This is a standard and correct **One-to-Many (1:N)** relationship. Each match has exactly **52 lineup rows** (26 players registered per team, for 2 teams). 
* **Power BI Recommendation**: 
  * Connect `matches.match_id` to `match_lineups.match_id` with **1-to-Many** cardinality.
  * Set the **Cross filter direction** to **Single** (where `matches` filters `match_lineups`), not *Both*, to avoid circular path issues.

### **2. Modeling the Role-Playing Dimension on `teams`**
* The `matches` table contains two foreign keys pointing to `teams.team_id`: `home_team_id` and `away_team_id`.
* **SQL Server**: Implement this using two distinct Foreign Key constraints:
  ```sql
  ALTER TABLE matches ADD CONSTRAINT FK_matches_home_team FOREIGN KEY (home_team_id) REFERENCES teams(team_id);
  ALTER TABLE matches ADD CONSTRAINT FK_matches_away_team FOREIGN KEY (away_team_id) REFERENCES teams(team_id);
  ```
* **Power BI**: Power BI does not allow two active relationships between the same two tables.
  * **Option A (Recommended)**: Import the `teams` table twice. Name the first copy **Home Teams** (joined to `home_team_id`) and the second copy **Away Teams** (joined to `away_team_id`). This avoids active/inactive relationship ambiguity.
  * **Option B**: Create one active relationship (e.g. `teams.team_id` to `home_team_id`) and one inactive relationship (to `away_team_id`), then activate the inactive relationship in DAX using `USERELATIONSHIP()`.

### **3. Why `matches_detailed.csv` Has No Relationships**
* **Answer**: `matches_detailed.csv` is a **denormalized** (flat) table. It is deliberately kept independent of the core relational model.
* It includes columns like `home_team_name`, `stadium_name`, `city`, and `referee_name` directly within the row, eliminating the need for database joins.
* **Usage**:
  * If you are building a **fully relational model** (Star/Snowflake Schema) in Power BI or SQL Server, **exclude `matches_detailed.csv`** entirely. Use the normalized `matches.csv`, `teams.csv`, `venues.csv`, etc., instead.
  * If you are creating a quick, simple flat dashboard or running basic pivot tables without joins, use **only `matches_detailed.csv`** as a standalone table.

### **4. Understanding `match_prediction_features.csv`**
* Similar to `matches_detailed.csv`, `match_prediction_features.csv` is a flat, denormalized spreadsheet designed specifically for **Machine Learning modeling** (training classifiers, predicting match outcomes, xG regression, etc.). It should **not** be joined to the core transactional relational model.

### **5. Universal Master Exports (`data/universal/`)**
* **`fifa_wc2026_universal_matches.csv` / `.parquet`** (104 rows $\times$ 80 columns): Single-table denormalized match master export combining `matches`, `tournament_stages`, `venues`, `referees`, `teams`, `match_team_stats`, and exact verified card/goal/assist/minute totals (`total_yellow_cards = 268`, `total_second_yellow_cards = 2`, `total_red_cards = 15`, `total_goals = 294`, `total_own_goals = 14`, `total_assists = 224`, `total_minutes_played = 211,421`).
* **`fifa_wc2026_universal_players.csv` / `.parquet`** (1,248 rows $\times$ 35 columns): Single-table denormalized player master export combining `squads_and_players`, `teams`, and `player_stats` for zero-join SQL, R (`sqldf`), and Python analysis.
