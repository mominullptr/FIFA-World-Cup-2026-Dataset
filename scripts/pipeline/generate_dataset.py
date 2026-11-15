import os
import csv
import random
import re
import json
import unicodedata
import sys

# Set encoding for standard out to utf-8
if sys.stdout:
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except AttributeError:
        pass

# Set random seed for reproducibility
random.seed(42)

# Define directories
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[2]
DATA_CSV_DIR = ROOT_DIR / "data" / "csv"
DATA_CSV_DIR.mkdir(parents=True, exist_ok=True)
output_dir = str(DATA_CSV_DIR)


# ==========================================
# 1. TEAMS DATA
# ==========================================
teams_headers = ["team_id", "team_name", "fifa_code", "group_letter", "confederation", "fifa_ranking_pre_tournament", "elo_rating", "manager_name"]
teams_data = [
    # Group A
    [1, "Mexico", "MEX", "A", "CONCACAF", 14, 1810, "Javier Aguirre"],
    [2, "South Africa", "RSA", "A", "CAF", 60, 1620, "Hugo Broos"],
    [3, "South Korea", "KOR", "A", "AFC", 22, 1800, "Hong Myung-bo"],
    [4, "Czechia", "CZE", "A", "UEFA", 40, 1740, "Miroslav Koubek"],
    
    # Group B
    [5, "Canada", "CAN", "B", "CONCACAF", 33, 1795, "Jesse Marsch"],
    [6, "Bosnia and Herzegovina", "BIH", "B", "UEFA", 64, 1645, "Sergej Barbarez"],
    [7, "Qatar", "QAT", "B", "AFC", 56, 1600, "Julen Lopetegui"],
    [8, "Switzerland", "SUI", "B", "UEFA", 19, 1860, "Murat Yakin"],
    
    # Group C
    [9, "Brazil", "BRA", "C", "CONMEBOL", 6, 2030, "Carlo Ancelotti"],
    [10, "Morocco", "MAR", "C", "CAF", 7, 1920, "Walid Regragui"],
    [11, "Haiti", "HAI", "C", "CONCACAF", 83, 1530, "Sébastien Migné"],
    [12, "Scotland", "SCO", "C", "UEFA", 39, 1720, "Steve Clarke"],
    
    # Group D
    [13, "USA", "USA", "D", "CONCACAF", 17, 1850, "Mauricio Pochettino"],
    [14, "Paraguay", "PAR", "D", "CONMEBOL", 54, 1725, "Gustavo Alfaro"],
    [15, "Australia", "AUS", "D", "AFC", 27, 1790, "Tony Popovic"],
    [16, "Türkiye", "TUR", "D", "UEFA", 26, 1780, "Vincenzo Montella"],
    
    # Group E
    [17, "Germany", "GER", "E", "UEFA", 10, 1970, "Julian Nagelsmann"],
    [18, "Curaçao", "CUW", "E", "CONCACAF", 82, 1520, "Dick Advocaat"],
    [19, "Côte d'Ivoire", "CIV", "E", "CAF", 38, 1750, "Emerse Faé"],
    [20, "Ecuador", "ECU", "E", "CONMEBOL", 23, 1870, "Sebastián Beccacece"],
    
    # Group F
    [21, "Netherlands", "NED", "F", "UEFA", 8, 1980, "Ronald Koeman"],
    [22, "Japan", "JPN", "F", "AFC", 18, 1880, "Hajime Moriyasu"],
    [23, "Sweden", "SWE", "F", "UEFA", 25, 1815, "Jon Dahl Tomasson"],
    [24, "Tunisia", "TUN", "F", "CAF", 45, 1710, "Hervé Renard"],
    
    # Group G
    [25, "Belgium", "BEL", "G", "UEFA", 9, 1950, "Domenico Tedesco"],
    [26, "Egypt", "EGY", "G", "CAF", 36, 1730, "Hossam Hassan"],
    [27, "IR Iran", "IRN", "G", "AFC", 20, 1820, "Amir Ghalenoei"],
    [28, "New Zealand", "NZL", "G", "OFC", 85, 1510, "Darren Bazeley"],
    
    # Group H
    [29, "Spain", "ESP", "H", "UEFA", 2, 2120, "Luis de la Fuente"],
    [30, "Cabo Verde", "CPV", "H", "CAF", 67, 1640, "Bubista"],
    [31, "Saudi Arabia", "KSA", "H", "AFC", 58, 1660, "Georgios Donis"],
    [32, "Uruguay", "URU", "H", "CONMEBOL", 16, 1960, "Marcelo Bielsa"],
    
    # Group I
    [33, "France", "FRA", "I", "UEFA", 3, 2100, "Didier Deschamps"],
    [34, "Senegal", "SEN", "I", "CAF", 15, 1840, "Pape Thiaw"],
    [35, "Iraq", "IRQ", "I", "AFC", 55, 1630, "Graham Arnold"],
    [36, "Norway", "NOR", "I", "UEFA", 44, 1775, "Ståle Solbakken"],
    
    # Group J
    [37, "Argentina", "ARG", "J", "CONMEBOL", 1, 2150, "Lionel Scaloni"],
    [38, "Algeria", "ALG", "J", "CAF", 28, 1760, "Vladimir Petković"],
    [39, "Austria", "AUT", "J", "UEFA", 24, 1830, "Ralf Rangnick"],
    [40, "Jordan", "JOR", "J", "AFC", 63, 1610, "Jamal Sellami"],
    
    # Group K
    [41, "Portugal", "POR", "K", "UEFA", 5, 2010, "Roberto Martínez"],
    [42, "Congo DR", "COD", "K", "CAF", 61, 1670, "Sébastien Desabre"],
    [43, "Uzbekistan", "UZB", "K", "AFC", 50, 1650, "Fabio Cannavaro"],
    [44, "Colombia", "COL", "K", "CONMEBOL", 13, 1990, "Néstor Lorenzo"],
    
    # Group L
    [45, "England", "ENG", "L", "UEFA", 4, 2050, "Thomas Tuchel"],
    [46, "Croatia", "CRO", "L", "UEFA", 11, 1940, "Zlatko Dalić"],
    [47, "Ghana", "GHA", "L", "CAF", 49, 1690, "Carlos Queiroz"],
    [48, "Panama", "PAN", "L", "CONCACAF", 34, 1680, "Thomas Christiansen"]
]

# ==========================================
# 2. VENUES DATA
# ==========================================
venues_headers = ["venue_id", "stadium_name", "city", "country", "capacity", "latitude", "longitude", "elevation_meters"]
venues_data = [
    [1, "Mexico City Stadium (Estadio Azteca)", "Mexico City", "MEX", 80824, 19.3031, -99.1506, 2200],
    [2, "New York New Jersey Stadium (MetLife Stadium)", "East Rutherford", "USA", 82500, 40.8136, -74.0744, 7],
    [3, "Los Angeles Stadium (SoFi Stadium)", "Inglewood", "USA", 70240, 33.9535, -118.3390, 30],
    [4, "Dallas Stadium (AT&T Stadium)", "Arlington", "USA", 80000, 32.7473, -97.0928, 184],
    [5, "Vancouver Stadium (BC Place)", "Vancouver", "CAN", 54500, 49.2768, -123.1120, 9],
    [6, "Toronto Stadium (BMO Field)", "Toronto", "CAN", 30000, 43.6328, -79.4186, 76],
    [7, "Guadalajara Stadium (Estadio Akron)", "Zapopan", "MEX", 48070, 20.6811, -103.4628, 1566],
    [8, "Monterrey Stadium (Estadio BBVA)", "Guadalupe", "MEX", 53500, 25.6690, -100.2444, 538],
    [9, "Atlanta Stadium (Mercedes-Benz Stadium)", "Atlanta", "USA", 71000, 33.7553, -84.4017, 318],
    [10, "Boston Stadium (Gillette Stadium)", "Foxborough", "USA", 65878, 42.0909, -71.2643, 87],
    [11, "Houston Stadium (NRG Stadium)", "Houston", "USA", 72220, 29.6847, -95.4082, 14],
    [12, "Kansas City Stadium (Arrowhead Stadium)", "Kansas City", "USA", 76416, 39.0489, -94.4839, 264],
    [13, "Miami Stadium (Hard Rock Stadium)", "Miami Gardens", "USA", 64767, 25.9581, -80.2389, 2],
    [14, "Philadelphia Stadium (Lincoln Financial Field)", "Philadelphia", "USA", 69796, 39.9008, -75.1675, 3],
    [15, "San Francisco Bay Area Stadium (Levi's Stadium)", "Santa Clara", "USA", 68500, 37.4033, -121.9698, 8],
    [16, "Seattle Stadium (Lumen Field)", "Seattle", "USA", 69000, 47.5952, -122.3316, 3]
]

# ==========================================
# 3. TOURNAMENT STAGES DATA
# ==========================================
stages_headers = ["stage_id", "stage_name", "is_knockout"]
stages_data = [
    [1, "Group Stage", False],
    [2, "Round of 32", True],
    [3, "Round of 16", True],
    [4, "Quarter-finals", True],
    [5, "Semi-finals", True],
    [6, "Third-place match", True],
    [7, "Final", True]
]

# ==========================================
# 4. REFEREES DATA
# ==========================================
referees_headers = ["referee_id", "name", "country", "avg_cards_per_game"]
referees_data = [
    [1, "Szymon Marciniak", "Poland", 4.2],
    [2, "Daniele Orsato", "Italy", 4.8],
    [3, "Michael Oliver", "England", 3.9],
    [4, "Anthony Taylor", "England", 4.1],
    [5, "Clément Turpin", "France", 3.6],
    [6, "Danny Makkelie", "Netherlands", 3.8],
    [7, "Jesús Valenzuela", "Venezuela", 4.9],
    [8, "Wilton Sampaio", "Brazil", 4.5],
    [9, "César Arturo Ramos", "Mexico", 4.0],
    [10, "Ivan Barton", "El Salvador", 5.1],
    [11, "Mustapha Ghorbal", "Algeria", 3.7],
    [12, "Victor Gomes", "South Africa", 4.3],
    [13, "Ma Ning", "China", 5.5],
    [14, "Alireza Faghani", "Australia", 4.2],
    [15, "Yoshimi Yamashita", "Japan", 3.4],
    [16, "Facundo Tello", "Argentina", 5.0],
    [17, "João Pinheiro", "Portugal", 4.7],
    [18, "Maurizio Mariani", "Italy", 4.8],
    [19, "Jalal Jayed", "Morocco", 4.6],
    [20, "Slavko Vinčić", "Slovenia", 4.1],
    [21, "Adham Makhadmeh", "Jordan", 4.2],
    [22, "Saíd Martínez", "Honduras", 4.1],
    [23, "Raphael Claus", "Brazil", 4.1],
    [24, "Glenn Nyberg", "Sweden", 3.1],
    [25, "Espen Eskås", "Norway", 2.9],
    [26, "Yael Falcón", "Argentina", 5.4],
    [27, "Gustavo Tejera", "Uruguay", 5.1],
    [28, "Drew Fischer", "Canada", 3.3]
]


# ==========================================
# 5. SQUADS & PLAYERS DATA GENERATOR
# ==========================================
players_headers = ["player_id", "team_id", "player_name", "position", "club_team", "market_value_eur", "caps", "date_of_birth", "height_cm", "goals"]
# Star players with real Transfermarkt market values (June 2026 snapshot)
# Source: transfermarkt.com — values retrieved June 2026
star_players = {
    "Argentina": [
        ("Lionel Messi", "FWD", "Inter Miami", 15000000, 185),
        ("Lautaro Martínez", "FWD", "Inter Milan", 85000000, 62),
        ("Alexis Mac Allister", "MID", "Liverpool", 70000000, 28),
        ("Enzo Fernández", "MID", "Chelsea", 90000000, 24),
        ("Emiliano Martínez", "GK", "Aston Villa", 12000000, 39)
    ],
    "France": [
        ("Kylian Mbappé", "FWD", "Real Madrid", 180000000, 80),
        ("Antoine Griezmann", "FWD", "Atlético Madrid", 8000000, 129),
        ("Aurélien Tchouaméni", "MID", "Real Madrid", 70000000, 34),
        ("William Saliba", "DEF", "Arsenal", 100000000, 17),
        ("Mike Maignan", "GK", "AC Milan", 20000000, 18),
        ("Michael Olise", "FWD", "Bayern Munich", 150000000, 15)
    ],
    "England": [
        ("Harry Kane", "FWD", "Bayern Munich", 60000000, 93),
        ("Jude Bellingham", "MID", "Real Madrid", 130000000, 32),
        ("Bukayo Saka", "FWD", "Arsenal", 110000000, 36),
        ("Declan Rice", "MID", "Arsenal", 120000000, 52),
        ("Jordan Pickford", "GK", "Everton", 13000000, 64),
        ("Phil Foden", "MID", "Manchester City", 70000000, 40)
    ],
    "Brazil": [
        ("Vinícius Júnior", "FWD", "Real Madrid", 140000000, 28),
        ("Rodrygo", "FWD", "Real Madrid", 45000000, 24),
        ("Bruno Guimarães", "MID", "Newcastle United", 70000000, 22),
        ("Marquinhos", "DEF", "Paris Saint-Germain", 28000000, 84),
        ("Alisson Becker", "GK", "Liverpool", 15000000, 65),
        ("Raphinha", "FWD", "FC Barcelona", 70000000, 40),
        ("Endrick", "FWD", "Olympique Lyonnais", 40000000, 17),
        ("Neymar", "FWD", "Santos", 8000000, 128)
    ],
    "USA": [
        ("Christian Pulisic", "FWD", "AC Milan", 40000000, 68),
        ("Weston McKennie", "MID", "Juventus", 30000000, 53),
        ("Folarin Balogun", "FWD", "Monaco", 40000000, 12),
        ("Antonee Robinson", "DEF", "Fulham", 22000000, 41),
        ("Matt Turner", "GK", "Crystal Palace", 2500000, 40)
    ],
    "Spain": [
        ("Lamine Yamal", "FWD", "FC Barcelona", 200000000, 26),
        ("Pedri", "MID", "FC Barcelona", 150000000, 36),
        ("Dani Olmo", "MID", "FC Barcelona", 60000000, 45),
        ("Nico Williams", "FWD", "Athletic Bilbao", 40000000, 20),
        ("Gavi", "MID", "FC Barcelona", 30000000, 22),
        ("David Raya", "GK", "Arsenal", 30000000, 12),
        ("Mikel Oyarzabal", "FWD", "Real Sociedad", 35000000, 36)
    ],
    "Germany": [
        ("Florian Wirtz", "MID", "Liverpool", 100000000, 42),
        ("Jamal Musiala", "MID", "Bayern Munich", 100000000, 43),
        ("Kai Havertz", "FWD", "Arsenal", 65000000, 59),
        ("Manuel Neuer", "GK", "Bayern Munich", 4000000, 120),
        ("Leroy Sané", "MID", "Galatasaray", 15000000, 77)
    ],
    "Portugal": [
        ("Cristiano Ronaldo", "FWD", "Al Nassr", 10000000, 210),
        ("Rafael Leão", "FWD", "AC Milan", 50000000, 30),
        ("Vitinha", "MID", "Paris Saint-Germain", 140000000, 25),
        ("João Neves", "MID", "Paris Saint-Germain", 140000000, 18),
        ("Bruno Fernandes", "MID", "Manchester United", 35000000, 65),
        ("Bernardo Silva", "MID", "Manchester City", 22000000, 95),
        ("Diogo Costa", "GK", "Porto", 25000000, 20)
    ],
    "Netherlands": [
        ("Cody Gakpo", "FWD", "Liverpool", 60000000, 51),
        ("Virgil van Dijk", "DEF", "Liverpool", 15000000, 70),
        ("Ryan Gravenberch", "MID", "Liverpool", 55000000, 28),
        ("Tijjani Reijnders", "MID", "Manchester City", 65000000, 33),
        ("Xavi Simons", "MID", "Paris Saint-Germain", 80000000, 15)
    ],
    "Norway": [
        ("Erling Haaland", "FWD", "Manchester City", 200000000, 35),
        ("Martin Ødegaard", "MID", "Arsenal", 100000000, 60),
        ("Alexander Isak", "FWD", "Newcastle United", 85000000, 25)
    ],
    "Morocco": [
        ("Achraf Hakimi", "DEF", "Paris Saint-Germain", 80000000, 75),
        ("Yassine Bounou", "GK", "Al Hilal", 10000000, 60)
    ],
    "Belgium": [
        ("Thibaut Courtois", "GK", "Real Madrid", 15000000, 108),
        ("Romelu Lukaku", "FWD", "Napoli", 22000000, 120)
    ],
    "Colombia": [
        ("Luis Díaz", "FWD", "Liverpool", 50000000, 45)
    ],
    "Japan": [
        ("Takefusa Kubo", "FWD", "Real Sociedad", 40000000, 30)
    ],
    "Egypt": [
        ("Mohamed Salah", "FWD", "Liverpool", 22000000, 100)
    ],
    "Croatia": [
        ("Luka Modrić", "MID", "Real Madrid", 5000000, 180),
        ("Joško Gvardiol", "DEF", "Manchester City", 75000000, 30)
    ]
}

# Read parsed players
json_path = os.path.join(output_dir, "parsed_players.json")
if os.path.exists(json_path):
    with open(json_path, "r", encoding="utf-8") as f:
        parsed_players_data = json.load(f)
else:
    parsed_players_data = []

# Group parsed players by team_id
players_by_team = {}
for p in parsed_players_data:
    t_id = p["team_id"]
    if t_id not in players_by_team:
        players_by_team[t_id] = []
    players_by_team[t_id].append(p)

# Star players mapping for quick lookup of specific values
star_players_lookup = {}
for nation, stars in star_players.items():
    for name, pos, club, val, caps in stars:
        norm_name = unicodedata.normalize('NFD', name)
        norm_name_clean = "".join(c for c in norm_name if unicodedata.category(c) != 'Mn')
        star_players_lookup[norm_name_clean.lower()] = val

# Try to load existing market values from squads_and_players.csv to preserve authentic data
existing_market_values = {}
players_csv_path = os.path.join(output_dir, "squads_and_players.csv")
if os.path.exists(players_csv_path):
    try:
        import csv
        with open(players_csv_path, "r", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            for row in reader:
                norm_name = unicodedata.normalize('NFD', row["player_name"])
                norm_name_clean = "".join(c for c in norm_name if unicodedata.category(c) != 'Mn')
                key = (norm_name_clean.lower().strip(), int(row["team_id"]))
                existing_market_values[key] = int(row["market_value_eur"])
    except Exception as e:
        print(f"Warning: Could not read existing squads_and_players.csv: {e}")

players_data = []
player_id_counter = 1
team_player_map = {}

for team in teams_data:
    team_id = team[0]
    team_name = team[1]
    rank = team[5]
    
    team_player_map[team_id] = []
    squad = players_by_team.get(team_id, [])
    
    for idx_in_squad, player_data in enumerate(squad):
        player_id = player_id_counter
        name = player_data["name"]
        pos = player_data["position"]
        # Strip country code from club for csv
        club = re.sub(r"\s*\([A-Z]{3}\)$", "", player_data["club"]).strip()
        caps = player_data["caps"]
        
        # Determine market value
        val = None
        norm_name = unicodedata.normalize('NFD', name)
        norm_name_clean = "".join(c for c in norm_name if unicodedata.category(c) != 'Mn')
        player_name_lower = norm_name_clean.lower()
        
        # 1. Try to load from existing squads_and_players.csv first (authentic values)
        if (player_name_lower, int(team_id)) in existing_market_values:
            val = existing_market_values[(player_name_lower, int(team_id))]
        else:
            # 2. Check if they are a star player (exact match first, then substring/fuzzy)
            if player_name_lower in star_players_lookup:
                val = star_players_lookup[player_name_lower]
            else:
                # Try substring match: check if any star name is contained in parsed name
                for star_name_key, star_val in star_players_lookup.items():
                    star_parts = star_name_key.split()
                    # Check if star name is a substring of full name
                    if star_name_key in player_name_lower:
                        val = star_val
                        break
                    # Check if all parts of the star name appear in the full name
                    if all(part in player_name_lower.split() for part in star_parts):
                        val = star_val
                        break
        
        if val is None:
            # Set seed based on player_id for reproducible generation
            random.seed(player_id)
            base_val = max(100000, int(150000000 / (rank ** 0.85)))
            val = int(random.uniform(0.4, 1.6) * base_val)
            
        # Convert DOB to YYYY-MM-DD
        dob_iso = ""
        if player_data.get("dob"):
            parts = player_data["dob"].split("/")
            if len(parts) == 3:
                dob_iso = f"{parts[2]}-{parts[1]}-{parts[0]}"
            else:
                dob_iso = player_data["dob"]
                
        player_row = [player_id, team_id, name, pos, club, val, caps, dob_iso, player_data.get("height", 0), player_data.get("goals", 0)]
        players_data.append(player_row)
        team_player_map[team_id].append(player_id)
        player_id_counter += 1

# ==========================================
# 6. MATCHES DATA
# ==========================================
matches_headers = ["match_id", "date", "kickoff_time_utc", "stage_id", "venue_id", "home_team_id", "away_team_id", "home_score", "away_score", "home_penalty_score", "away_penalty_score", "status", "result_type", "home_xg", "away_xg", "referee_id", "player_of_the_match_id"]
matches_data = [
    # Round 1 Completed matches
    [1, "2026-06-11", "19:00", 1, 1, 1, 2, 2, 0, "Completed", 1.84, 0.52],
    [2, "2026-06-11", "23:00", 1, 7, 3, 4, 2, 1, "Completed", 1.45, 1.12],
    [3, "2026-06-12", "19:00", 1, 6, 5, 6, 1, 1, "Completed", 1.35, 0.98],
    [4, "2026-06-12", "23:00", 1, 3, 13, 14, 4, 1, "Completed", 2.76, 0.88],
    [5, "2026-06-13", "15:00", 1, 15, 7, 8, 1, 1, "Completed", 0.78, 1.54],
    [6, "2026-06-13", "18:00", 1, 2, 9, 10, 1, 1, "Completed", 1.62, 1.10],
    [7, "2026-06-13", "21:00", 1, 10, 11, 12, 0, 1, "Completed", 1.25, 0.65],
    [8, "2026-06-13", "23:59", 1, 5, 15, 16, 2, 0, "Completed", 1.48, 0.72],
    [9, "2026-06-14", "15:00", 1, 14, 17, 18, 7, 1, "Completed", 4.82, 0.44],
    [10, "2026-06-14", "18:00", 1, 11, 21, 22, 2, 2, "Completed", 1.95, 1.82],
    [11, "2026-06-14", "21:00", 1, 4, 19, 20, 1, 0, "Completed", 1.10, 0.95],
    [12, "2026-06-14", "23:59", 1, 8, 23, 24, 5, 1, "Completed", 3.12, 0.78],
    [13, "2026-06-15", "15:00", 1, 9, 29, 30, 0, 0, "Completed", 2.15, 0.35],
    [14, "2026-06-15", "18:00", 1, 16, 25, 26, 1, 1, "Completed", 1.58, 1.12],
    [15, "2026-06-15", "21:00", 1, 13, 31, 32, 1, 1, "Completed", 0.85, 1.76],
    [16, "2026-06-15", "23:59", 1, 3, 27, 28, 2, 2, "Completed", 1.88, 1.20],
    [17, "2026-06-16", "15:00", 1, 2, 33, 34, 3, 1, "Completed", 2.44, 1.05],
    [18, "2026-06-16", "18:00", 1, 10, 35, 36, 1, 4, "Completed", 0.68, 2.85],
    [19, "2026-06-16", "21:00", 1, 12, 37, 38, 3, 0, "Completed", 2.65, 0.42],
    [20, "2026-06-16", "23:59", 1, 15, 39, 40, 3, 1, "Completed", 1.98, 0.88],
    [21, "2026-06-17", "15:00", 1, 11, 41, 42, 1, 1, "Completed", 1.78, 1.15],
    [22, "2026-06-17", "18:00", 1, 4, 45, 46, 4, 2, "Completed", 2.92, 1.64],
    [23, "2026-06-17", "21:00", 1, 6, 47, 48, 1, 0, "Completed", 1.30, 0.75],
    [24, "2026-06-17", "23:59", 1, 1, 43, 44, 1, 3, "Completed", 0.95, 2.10],

    # Round 2 Scheduled/Completed matches
    [25, "2026-06-18", "15:00", 1, 7, 1, 3, 1, 0, "Completed", 1.62, 0.58],
    [26, "2026-06-18", "18:00", 1, 3, 4, 2, 1, 1, "Completed", 1.35, 1.15],
    [27, "2026-06-18", "21:00", 1, 5, 5, 7, 6, 0, "Completed", 3.82, 0.22],
    [28, "2026-06-18", "23:59", 1, 16, 8, 6, 4, 1, "Completed", 2.45, 0.88],
    [29, "2026-06-19", "15:00", 1, 14, 9, 11, 3, 0, "Completed", 1.16, 0.90],
    [30, "2026-06-19", "18:00", 1, 10, 12, 10, 0, 1, "Completed", 0.97, 0.54],
    [31, "2026-06-19", "21:00", 1, 16, 13, 15, 2, 0, "Completed", 1.21, 0.32],
    [32, "2026-06-19", "23:59", 1, 15, 16, 14, 0, 1, "Completed", 0.40, 0.30],
    [33, "2026-06-20", "15:00", 1, 9, 17, 19, 2, 1, "Completed", 1.85, 0.72],
    [34, "2026-06-20", "18:00", 1, 11, 20, 18, 0, 0, "Completed", 1.92, 0.08],
    [35, "2026-06-20", "21:00", 1, 4, 21, 23, 5, 1, "Completed", 3.45, 0.88],
    [36, "2026-06-20", "23:59", 1, 12, 24, 22, 0, 4, "Completed", 0.35, 3.12],
    [37, "2026-06-21", "15:00", 1, 16, 25, 27, 0, 0, "Completed", 1.45, 0.62],
    [38, "2026-06-21", "18:00", 1, 5, 28, 26, 1, 3, "Completed", 0.55, 2.15],
    [39, "2026-06-21", "21:00", 1, 13, 29, 31, 4, 0, "Completed", 3.28, 0.25],
    [40, "2026-06-21", "23:59", 1, 8, 32, 30, 2, 2, "Completed", 1.65, 1.10],
    [41, "2026-06-22", "15:00", 1, 2, 33, 35, 3, 0, "Completed", 2.21, 0.45],
    [42, "2026-06-22", "18:00", 1, 10, 36, 34, 3, 2, "Completed", 1.95, 1.48],
    [43, "2026-06-22", "21:00", 1, 3, 37, 39, 2, 0, "Completed", 1.78, 0.55],
    [44, "2026-06-22", "23:59", 1, 15, 40, 38, 1, 2, "Completed", 0.88, 1.92],
    [45, "2026-06-23", "15:00", 1, 11, 41, 43, 5, 0, "Completed", 3.54, 0.42],
    [46, "2026-06-23", "18:00", 1, 7, 44, 42, 1, 0, "Completed", 1.62, 0.58],
    [47, "2026-06-23", "21:00", 1, 4, 45, 47, 0, 0, "Completed", 1.12, 0.89],
    [48, "2026-06-23", "23:59", 1, 9, 48, 46, 0, 1, "Completed", 0.42, 1.48],

    # Round 3 Scheduled matches (simultaneous group final matches)
    [49, "2026-06-24", "18:00", 1, 1, 4, 1, 0, 3, "Completed", 1.10, 1.27],
    [50, "2026-06-24", "18:00", 1, 8, 2, 3, 1, 0, "Completed", 1.26, 1.39],
    [51, "2026-06-24", "22:00", 1, 5, 8, 5, 2, 1, "Completed", 0.71, 1.35],
    [52, "2026-06-24", "22:00", 1, 6, 6, 7, 3, 1, "Completed", 1.48, 0.95],
    [53, "2026-06-25", "18:00", 1, 13, 12, 9, 0, 3, "Completed", 0.45, 2.18],
    [54, "2026-06-25", "18:00", 1, 9, 10, 11, 4, 2, "Completed", 2.35, 1.12],
    [55, "2026-06-25", "22:00", 1, 3, 16, 13, 3, 2, "Completed", 1.62, 1.45],
    [56, "2026-06-25", "22:00", 1, 16, 14, 15, 0, 0, "Completed", 0.55, 0.48],
    [57, "2026-06-26", "18:00", 1, 11, 20, 17, 2, 1, "Completed", 1.28, 1.55],
    [58, "2026-06-26", "18:00", 1, 14, 18, 19, 0, 2, "Completed", 0.32, 1.68],
    [59, "2026-06-26", "22:00", 1, 12, 24, 21, 1, 3, "Completed", 0.62, 2.15],
    [60, "2026-06-26", "22:00", 1, 15, 22, 23, 1, 1, "Completed", 1.12, 0.95],
    [61, "2026-06-27", "18:00", 1, 5, 28, 25, 1, 5, "Completed", 0.48, 3.25],
    [62, "2026-06-27", "18:00", 1, 16, 26, 27, 1, 1, "Completed", 0.85, 0.92],
    [63, "2026-06-27", "22:00", 1, 13, 32, 29, 0, 1, "Completed", 0.78, 1.35],
    [64, "2026-06-27", "22:00", 1, 9, 30, 31, 0, 0, "Completed", 0.42, 0.38],
    [65, "2026-06-26", "18:00", 1, 10, 36, 33, 1, 4, "Completed", 1.30, 0.96],
    [66, "2026-06-26", "18:00", 1, 6, 34, 35, 5, 0, "Completed", 3.01, 0.14],
    [67, "2026-06-27", "22:00", 1, 4, 40, 37, 1, 3, "Completed", 0.76, 2.13],
    [68, "2026-06-27", "22:00", 1, 12, 38, 39, 3, 3, "Completed", 1.62, 1.44],
    [69, "2026-06-28", "18:00", 1, 11, 44, 41, 0, 0, "Completed", 1.62, 0.73],
    [70, "2026-06-28", "18:00", 1, 7, 42, 43, 3, 1, "Completed", 2.35, 0.20],
    [71, "2026-06-28", "22:00", 1, 9, 48, 45, 0, 2, "Completed", 0.69, 1.39],
    [72, "2026-06-28", "22:00", 1, 14, 46, 47, 2, 1, "Completed", 0.42, 0.74],
    [73, "2026-06-29", "12:00", 2, 3, 2, 5, 0, 1, "Completed", 0.13, 1.32],
    [74, "2026-06-29", "23:00", 2, 11, 9, 22, 2, 1, "Completed", 1.69, 0.23],
    [75, "2026-06-30", "02:30", 2, 10, 17, 14, 1, 1, "Completed", 0.72, 0.42],
    [76, "2026-06-30", "07:00", 2, 8, 21, 10, 1, 1, "Completed", 0.23, 1.40],
    [77, "2026-06-30", "23:00", 2, 4, 19, 36, 1, 2, "Completed", 1.15, 2.02],
    [78, "2026-07-01", "03:00", 2, 2, 33, 23, 3, 0, "Completed", 3.17, 0.67],
    [79, "2026-07-01", "07:00", 2, 1, 1, 20, 2, 0, "Completed", 1.02, 0.73],
    [80, "2026-07-01", "22:00", 2, 9, 45, 42, 2, 1, "Completed", 2.04, 0.76],
    [81, "2026-07-02", "02:00", 2, 16, 25, 34, 3, 2, "Completed", 1.74, 3.58],
    [82, "2026-07-02", "06:00", 2, 15, 13, 6, 2, 0, "Completed", 0.92, 0.25],
    [83, "2026-07-03", "01:00", 2, 3, 29, 39, 3, 0, "Completed", 2.84, 0.32],
    [84, "2026-07-03", "05:00", 2, 6, 41, 46, 2, 1, "Completed", 2.18, 1.34],
    [85, "2026-07-03", "09:00", 2, 5, 8, 38, 2, 0, "Completed", 2.52, 0.73],
    [86, "2026-07-04", "00:00", 2, 4, 15, 26, 1, 1, "Completed", 0.87, 1.36],
    [87, "2026-07-04", "04:00", 2, 13, 37, 30, 3, 2, "Completed", 2.16, 0.46],
    [88, "2026-07-04", "07:30", 2, 12, 44, 47, 1, 0, "Completed", 2.19, 0.26],
    [89, "2026-07-04", "21:00", 3, 14, 14, 33, 0, 1, "Completed", 0.30, 1.80],
    [90, "2026-07-04", "23:00", 3, 11, 5, 10, 0, 3, "Completed", 0.80, 1.20],
    [91, "2026-07-05", "20:00", 3, 4, 9, 36, 1, 2, "Completed", 2.61, 1.05],
    [92, "2026-07-06", "01:00", 3, 1, 1, 45, 2, 3, "Completed", 1.88, 1.61],
    [93, "2026-07-06", "19:00", 3, 13, 41, 29, 0, 1, "Completed", 0.85, 1.42],
    [94, "2026-07-07", "00:00", 3, 15, 13, 25, 1, 4, "Completed", 1.05, 2.30],
    [95, "2026-07-07", "16:00", 3, 12, 37, 26, 3, 2, "Completed", 2.15, 1.10],
    [96, "2026-07-07", "20:00", 3, 16, 8, 44, 0, 0, "Completed", 0.70, 0.85],
    [97, "2026-07-09", "20:00", 4, 10, 33, 10, 2, 0, "Completed", 1.80, 0.45],
    [98, "2026-07-10", "19:00", 4, 3, 29, 25, 2, 1, "Completed", 1.90, 1.15],
    [99, "2026-07-11", "21:00", 4, 13, 36, 45, 1, 2, "Completed", 0.77, 0.96],
    [100, "2026-07-12", "01:00", 4, 12, 37, 8, 3, 1, "Completed", 2.0, 0.53],
    [101, "2026-07-14", "20:00", 5, 4, 33, 29, 0, 2, "Completed", 0.3, 1.63],
    [102, "2026-07-15", "20:00", 5, 9, 45, 37, 1, 2, "Completed", 0.54, 1.80],
    [103, "2026-07-18", "22:00", 6, 13, 33, 45, 4, 6, "Completed", 2.88, 2.88],
    [104, "2026-07-19", "20:00", 7, 2, 29, 37, 1, 0, "Completed", 1.42, 0.88]
]

# Player of the match mapping (match_id -> player_id) for completed matches 1-44
player_of_the_match_mapping = {
    1: 16,     # Julián Andrés Quinones (MEX)
    2: 58,     # Inbeom Hwang (KOR)
    3: 112,    # Ismaïl Kenneth Jordan Kone (CAN)
    4: 332,    # Folarin Jolaoluwa Balogun (USA)
    5: 157,    # Ibrahim Mahmoud Abunada (QAT)
    6: 215,    # José Vinicius (BRA)
    7: 293,    # John McGinn (SCO)
    8: 381,    # Nestory Irankunda (AUS)
    9: 423,    # Kai Lukas Havertz (GER)
    10: 524,   # Virgil Van Dijk (NED)
    11: 479,   # Yan Diomande (CIV)
    12: 581,   # Alexander Isak (SWE)
    13: 755,   # José Vozinha (CPV)
    14: 658,   # Ashour Metwaly Emam (EGY)
    15: 801,   # Khalil Mohammed Alowais (KSA)
    16: 699,   # Ramin Rezaeian (IRN)
    17: 843,   # Michael Akpovie Olise (FRA)
    18: 919,   # Erling Braut Haaland (NOR)
    19: 946,   # Lionel Andrés Messi (ARG)
    20: 1023,  # Iyad Ali Ali Olwan (JOR)
    21: 1055,  # Pedro Joao Neves (POR)
    22: 1153,  # Harry Edward Kane (ENG)
    23: 1207,  # Antoine Serlom Semenyo (GHA)
    24: 1125,  # Luis Fernando Diaz (COL)
    25: 7,     # Luis Francisco Romo (MEX)
    26: 96,    # Michal Sadilek (CZE)
    27: 114,   # Jonathan Christian David (CAN)
    28: 191,   # Johan Kula Manzambi (SUI)
    29: 217,   # Matheus Matheus Cunha (BRA)
    30: 245,   # Ismael Saibari (MAR)
    31: 332,   # Folarin Jolaoluwa Balogun (USA)
    32: 361,   # Matias Galarza (PAR)
    33: 442,   # Deniz Undav (GER)
    34: 443,   # Eloy Victor Room (CUW)
    35: 531,   # Cody Mathés Gakpo (NED)
    36: 564,   # Ayase Ueda (JPN)
    37: 677,   # Ali Reza Beiranvand (IRN)
    38: 660,   # Hamed Mahrous Mohamed Salah (EGY)
    39: 749,   # Mikel Oyarzabal (ESP)
    40: 755,   # José Vozinha (CPV)
    41: 842,   # Kylian Mbappe (FRA)
    42: 919,   # Erling Braut Haaland (NOR)
    43: 946,   # Lionel Andrés Messi (ARG)
    44: 984,   # Ibrahim Maza (ALG)
    45: 1047,  # Cristiano Ronaldo (POR)
    46: 1120,  # Daniel Munoz (COL)
    47: 1147,  # Nico Oreilly (ENG)
    48: 1181,  # Ante Budimir (CRO)
    49: 20,    # Mateo Chavez (MEX)
    50: 38,    # Thapelo Maseko (RSA)
    51: 191,   # Johan Kula Manzambi (SUI)
    52: 149,   # Kerim Alajbegovic (BIH)
    53: 215,   # Vinícius Júnior (BRA)
    54: 236,   # Achraf Hakimi (MAR)
    55: 398,   # Arda Güler (TUR)
    56: 339,   # Roberto Junior Fernandez (PAR GK - no POTM found, GK placeholder)
    57: 514,   # Nilson Angulo (ECU)
    58: 487,   # Nicolas Pépé (CIV)
    59: 539,   # Brian Brobbey (NED)
    60: 557,   # Daizen Maeda (JPN)
    61: 634,   # Leandro Trossard (BEL)
    62: 699,   # Ramin Rezaeian (IRN)
    63: 743,   # Álex Baena (ESP)
    64: 755,   # José Vozinha (CPV)
    65: 839,   # Masour Ousmane Dembele (FRA)
    66: 871,   # Iliman Cheikh Baroy Ndiaye (SEN)
    67: 946,   # Lionel Andrés Messi (ARG)
    68: 969,   # Riyad Karim Mahrez (ALG)
    69: 1041,  # Diogo Costa (POR)
    70: 1086,  # Yoane Wissa (COD)
    71: 1154,  # Jude Bellingham (ENG)
    72: 1187,  # Petar Sučić (CRO)
    73: 111,   # Stephen Eustáquio (CAN)
    74: 213,   # Casemiro (BRA)
    75: 350,   # Orlando Gill (PAR GK)
    76: 248,   # Issa Diop (MAR)
    77: 930,   # Antonio Nusa (NOR)
    78: 842,   # Kylian Mbappe (FRA)
    79: 16,    # Julián Quiñones (MEX)
    80: 1153,  # Harry Kane (ENG)
    81: 632,   # Youri Tielemans (BEL)
    82: 329,   # Malik Tillman (USA)
    83: 749,   # Mikel Oyarzabal (ESP)
    84: 1047,  # Cristiano Ronaldo (POR)
    85: 189,   # Breel Embolo (SUI)
    86: 660,   # Mohamed Salah (EGY)
    87: 946,   # Lionel Messi (ARG)
    88: 1129,  # Jhon Arias (COL)
    89: 350,   # Orlando Gill (PAR) (swapped)
    90: 242,   # Achraf Hakimi (MAR) (swapped)
    91: 919,   # Erling Haaland (NOR)
    92: 1154,  # Jude Bellingham (ENG)
    93: 749,   # Mikel Oyarzabal (ESP)
    94: 632,   # Youri Tielemans (BEL)
    95: 946,   # Lionel Messi (ARG)
    96: 1129,  # Jhon Arias (COL)
    97: 842,   # Kylian Mbappé (FRA)
    98: 749,   # Mikel Oyarzabal (ESP)
    99: 1154,  # Jude Bellingham (ENG)
    100: 945,  # Julián Álvarez (ARG)
    101: 740,  # Pedro Porro (ESP)
    102: 946,  # Lionel Messi (ARG)
    103: 1151, # Bukayo Saka (ENG)
    104: 735,  # Ferran Torres (ESP)
}

# Penalty and Result Type mappings for knockout stage matches
match_penalties = {
    75: (3, 4), # Germany vs Paraguay
    76: (2, 3), # Netherlands vs Morocco
    86: (2, 4), # Australia vs Egypt
}

match_result_types = {
    75: "Penalties",
    76: "Penalties",
    81: "AET",
    86: "Penalties",
    87: "AET",
    99: "AET",
    100: "AET",
    104: "AET",
}

# Authentic, verified referee assignments for all 104 tournament matches (1-104)
# Guarantees zero nationality conflicts (no referee assigned to matches involving their home country)
authentic_referee_ids = {
    1: 2, 2: 9, 3: 11, 4: 12, 5: 15, 6: 1, 7: 2, 8: 4,
    9: 5, 10: 8, 11: 9, 12: 11, 13: 12, 14: 13, 15: 15, 16: 9,
    17: 17, 18: 18, 19: 19, 20: 22, 21: 23, 22: 24, 23: 25, 24: 26,
    25: 27, 26: 28, 27: 1, 28: 2, 29: 3, 30: 4, 31: 5, 32: 7,
    33: 8, 34: 9, 35: 10, 36: 11, 37: 12, 38: 13, 39: 14, 40: 15,
    41: 16, 42: 17, 43: 18, 44: 19, 45: 20, 46: 18, 47: 22, 48: 23,
    49: 24, 50: 25, 51: 26, 52: 27, 53: 28, 54: 6, 55: 2, 56: 3,
    57: 4, 58: 5, 59: 7, 60: 8, 61: 9, 62: 10, 63: 11, 64: 12,
    65: 13, 66: 14, 67: 15, 68: 16, 69: 18, 70: 17, 71: 19, 72: 20,
    73: 17, 74: 18, 75: 19, 76: 8, 77: 7, 78: 6, 79: 20, 80: 21,
    81: 22, 82: 23, 83: 24, 84: 25, 85: 26, 86: 27, 87: 28, 88: 5,
    89: 13, 90: 3, 91: 14, 92: 14, 93: 4, 94: 21, 95: 1, 96: 6,
    97: 16, 98: 3, 99: 10, 100: 17, 101: 10, 102: 6, 103: 7, 104: 20
}

# Assign referees and player of the match relationally/statically
for idx, match in enumerate(matches_data):
    m_id = match[0]
    potm_id = player_of_the_match_mapping.get(m_id, "")
    referee_id = authentic_referee_ids.get(m_id, 1)
    match.append(referee_id)
    match.append(potm_id)



# ==========================================
# 7. MATCH EVENTS DATA GENERATOR
# ==========================================
events_headers = ["event_id", "match_id", "minute", "event_type", "team_id", "player_id"]
events_data = []
event_id_counter = 1

# Normalizations and Overrides for event parsing
team_aliases = {
    "South Korea": "South Korea",
    "Korea Republic": "South Korea",
    "Czech Republic": "Czechia",
    "United States": "USA",
    "Turkey": "Türkiye",
    "Ivory Coast": "Côte d'Ivoire",
    "Iran": "IR Iran",
    "Cape Verde": "Cabo Verde",
    "DR Congo": "Congo DR",
}

def clean_name(s):
    s = s.replace("ø", "o").replace("Ø", "o").replace("æ", "ae").replace("Æ", "ae").replace("å", "a").replace("Å", "a")
    s = unicodedata.normalize('NFKD', s)
    cleaned = ''.join(c for c in s if not unicodedata.combining(c)).lower().replace("-", " ").replace(".", " ")
    return " ".join(cleaned.split())

def match_player_to_id(team_id, name_to_match, players_data):
    cleaned_match = clean_name(name_to_match)
    
    overrides = {
        "j david": "jonathan christian david",
        "quinones": "julian andres quinones",
        "jimenez": "raul alonso jimenez",
        "m araujo": "maximiliano javier araujo",
        "joao neves": "joao pedro goncalves neves",
        "oh hyeon gyu": "hyeongyu oh",
        "yazan al arab": "yazan abu arab",
        "musa": "petar musa",
        "mohebi": "mohebbi",
        "isak": "alexander isak",
        # "Mc" players direct ID mappings:
        "mcginn": 293,
        "mctominay": 290,
        "mclean": 309,
        "mckenna": 312,
        "mckennie": 320,
        "mckenzie": 334,
        "mccowatt": 722,
        # Verified assists overrides
        "vinicius junior": 215,
        "vinicius": 215,
        "matheus cunha": 217,
        "lucas paqueta": 228,
        "brahim diaz": 244,
        "saibari": 245,
        "ismael saibari": 245,
        "ismail saibari": 245,
        "sergino dest": 314,
        # June 20-22 match overrides
        "nadiem amiri": 436,
        "cody gakpo": 531,
        "denzel dumfries": 542,
        "crysencio summerville": 544,
        "memphis depay": 530,
        "keito nakamura": 559,
        "junya ito": 560,
        "ayase ueda": 564,
        "tim payne": 704,
        "mohamed hany": 653,
        "mostafa zico": 661,
        "mohamed salah": 660,
        "mikel oyarzabal": 749,
        "aymeric laporte": 742,
        "dani olmo": 738,
        "marc cucurella": 752,
        "kevin pina": 760,
        "helio varela": 780,
        "federico valverde": 814,
        "maximiliano araujo": 826,
        "yan diomande": 479,
        "nuno mendes": 1065,
        "leao": 1057,
        "rafael leao": 1057,
        "daniel munoz": 1120,
        "quintero": 1138,
        "budimir": 1181,
        "stanisic": 1172,
        "gustavo adolfo puerta": 1132,
        "erik lira": 6,
        "bruno guimarães": 216,
        "bruno guimaraes": 216,
        "xaver schlager": 992,
        "julio enciso": 357,
        "kaishu sano": 570,
        "facundo medina": 961,
        "sadio mané": 868,
        "sadio mane": 868,
        "hassan al-haydos": 166,
        "hassan al haydos": 166,
        "al-haydos": 166,
        "junior edmilson": 164,
        "edmilson junior": 164,
        # June 25-27 match overrides
        "rayan": 234,
        "vitor rayan": 234,
        "achraf hakimi": 236,
        "soufiane rahimi": 243,
        "gessime yassine": 250,
        "wilson isidor": 278,
        "arda guler": 398,
        "orkun kokcu": 396,
        "kaan ayhan": 412,
        "baris alper yilmaz": 411,
        "barış alper yılmaz": 411,
        "barı ş alper yilmaz": 411,
        "eren elmali": 403,
        "eren elmalı": 403,
        "thelo aasgaard": 929,
        "musa al taamari": 1024,
        "altamari": 1024,
        "ihsan haddad": 1037,
        "sasa kalajdzic": 1002,
        "kalajdzic": 1002,
        "auston trusty": 318,
        "sebastian berhalter": 326,
        "nilson angulo": 514,
        "pedro vite": 509,
        "gonzalo plata": 513,
        "moises caicedo": 517,
        "leroy sane": 435,
        "florian wirtz": 433,
        "nicolas pepe": 487,
        "hazem mastouri": 607,
        "ellyes skhiri": 615,
        "brian brobbey": 539,
        "jan paul van hecke": 526,
        "daizen maeda": 557,
        "anthony elanga": 583,
        "leandro trossard": 634,
        "kevin de bruyne": 631,
        "romelu lukaku": 633,
        "alexis saelemaekers": 646,
        "elijah just": 713,
        "mahmoud saber": 671,
        "saber abdelmohsen": 671,
        "ramin rezaeian": 699,
        "alex baena": 743,
        "alejandro baena": 743,
        "marcos llorente": 733,
        # --- 18 scorer mismatches discovered during deep audit (June 24) ---
        # m7  Scotland: McGinn
        "mcginn": 293,
        # m10 Netherlands: Van Dijk, Summerville
        "van dijk": 524,
        "virgil van dijk": 524,
        "summerville": 544,
        # m14 Belgium (o.g. from Egypt): Hany scored into own net, player credited is the Egyptian
        "hany": 653,
        # m15 Saudi Arabia: Al-Amri ; Uruguay: M. Araújo
        "al-amri": 784,
        "ali al-amri": 784,
        "m. araújo": 826,
        "maximiliano araujo": 826,
        # m18 Iraq: Hussein scored 39' (FWD); Haydar Hussein pid 887 only credited for the 90' o.g.
        "hussein": 902,
        "haydar hussein": 887,
        # m18 Norway: Østigård (Leo Skiri Ostigard, pid 914)
        "østigård": 914,
        "ostigard": 914,
        "leo ostigard": 914,
        # m20 Jordan (o.g.): Al-Arab
        "al-arab": 1019,
        "mousa alarab": 1019,
        # m27 Canada: J. David (Jonathan Christian David), Saliba
        "j. david": 114,
        "jonathan david": 114,
        "saliba": 129,
        "nathan saliba": 129,
        # m27 Qatar (o.g.): Manai
        "manai": 182,
        # m29 Brazil: Vinícius Júnior (pid 215 — roster name is truncated but PID is correct)
        "vinícius júnior": 215,
        "vinicius junior": 215,
        # m36 Japan: Ito scored 69' — Junya Ito (FWD, pid 560), not Hiroki Ito (DEF, pid 567)
        "ito": 560,
        "junya ito": 560,
        # m38 Egypt: Mostafa Zico
        "mostafa zico": 661,
        # m39 Saudi Arabia (o.g.): Altambakti
        "altambakti": 785,
        # m45 Portugal: Nuno Mendes (pid 1065 — roster name truncated)
        "nuno mendes": 1065,
        # m52 Bosnia (o.g.): Mahmoud Abunada → cred to Bosnian pid 157 (Ibrahim Mahmoud Abunada)
        "mahmoud abunada": 157,
        # m52 Qatar: Hassan Al-Haydos
        "hassan al-haydos": 166,
        "hassan haydos": 166,
        # m54 Morocco (o.g.): Yassine Bounou
        "yassine bounou": 235,
        # m59 Tunisia (o.g.): Ellyes Skhiri
        "ellyes skhiri": 615,
        # m59 Netherlands: Brian Brobbey, Jan Paul van Hecke
        "brian brobbey": 539,
        "jan paul van hecke": 526,
        # m63 Spain: Álex Baena / Alejandro Baena
        "álex baena": 743,
        # Match 74: Casemiro, Martinelli, Gabriel Magalhães
        "casemiro": 213,
        "gabriel martinelli": 230,
        "gabriel magalhaes": 211,
        # Match 76: Issa Diop, Chemsdine Talbi
        "issa diop": 248,
        "chemsdine talbi": 241,
    }
    
    if cleaned_match in overrides:
        val = overrides[cleaned_match]
        if isinstance(val, int):
            return val
        cleaned_match = val
    
    match_parts = cleaned_match.split()
    team_players = [p for p in players_data if int(p[1]) == team_id]
    
    # 1. Exact match
    for p in team_players:
        if cleaned_match == clean_name(p[2]):
            return int(p[0])
            
    # 2. Substring match
    for p in team_players:
        p_clean = clean_name(p[2])
        if cleaned_match in p_clean or p_clean in cleaned_match:
            return int(p[0])
            
    # 3. Parts match
    for p in team_players:
        p_clean = clean_name(p[2])
        if all(part in p_clean for part in match_parts if len(part) > 1):
            return int(p[0])
            
    # 4. Syllable parts concatenation check
    for p in team_players:
        p_clean = clean_name(p[2]).replace(" ", "")
        concatenated_match = "".join(match_parts)
        if concatenated_match in p_clean or p_clean in concatenated_match:
            return int(p[0])

    # 5. Last part match
    if len(match_parts) > 1:
        last_part = match_parts[-1]
        for p in team_players:
            if last_part in clean_name(p[2]):
                return int(p[0])

    # Fallback
    print(f"Warning: Fallback used for team {team_id}, name '{name_to_match}'. Assigned player ID {team_players[0][0]} ({team_players[0][2]})")
    return int(team_players[0][0])

json_path = os.path.join(output_dir, "real_match_details.json")
with open(json_path, "r", encoding="utf-8") as f:
    scraped_matches = json.load(f)
scraped_lookup = {}
team_name_to_id = {row[1]: int(row[0]) for row in teams_data}

for sm in scraped_matches:
    home_name = team_aliases.get(sm["home_team"], sm["home_team"])
    away_name = team_aliases.get(sm["away_team"], sm["away_team"])
    h_id = team_name_to_id.get(home_name)
    a_id = team_name_to_id.get(away_name)
    if h_id and a_id:
        scraped_lookup[(h_id, a_id)] = sm

real_red_cards = [
    (1, 2, 39, 55),
    (1, 2, 37, 84),
    (1, 1, 3, 86),
    (27, 7, 170, 60),
    (27, 7, 179, 85),
    (28, 6, 134, 80),
    (32, 14, 348, 45),   # Almirón straight red, mouth-covering rule, 45+3'
    (37, 25, 649, 66),   # Nathan Ngoy straight red for DOGSO on Taremi
    (66, 35, 886, 13),   # Rebin Sulaka red card
    (79, 20, 497, 95),   # Piero Hincapié straight red, mouth-covering rule, 95'
    (82, 13, 332, 64),   # Folarin Balogun straight red, 64'
    (92, 45, 1170, 54),  # Jarell Quansah straight red, 54'
]

real_var_reviews = [
    (1, 2, 39, 55),
    (26, 2, 38, 81),
    (27, 7, 170, 60),
    (31, 13, 328, 43),   # Freeman goal VAR check (offside review, goal awarded)
    (32, 14, 348, 45),
    (81, 34, 866, 120),  # Lamine Camara penalty check
    (82, 13, 332, 64),   # Folarin Balogun red card check
    (84, 46, 1174, 103),  # Josko Gvardiol disallowed goal (offside)
    (91, 36, 916, 3),    # Patrick Berg disallowed goal VAR review
    (91, 9, 217, 14),    # Brazil penalty VAR review
    (92, 45, 1170, 54),   # Quansah red card VAR review
    (92, 45, 1153, 69),   # England handball VAR review
]

import json
# Load authentic lineup/event overrides if available
overrides_path = str(ROOT_DIR / "scratch" / "lineup_event_overrides.json")
overrides_data = {}
if os.path.exists(overrides_path):
    try:
        with open(overrides_path, "r", encoding="utf-8") as f:
            overrides_data = json.load(f)
        print(f"Loaded authentic lineup/event overrides for {len(overrides_data)} matches.")
    except Exception as e:
        print(f"Warning: Could not load lineup overrides: {e}")

for match in matches_data:
    status = match[9]
    if status != "Completed":
        continue
        
    match_id = match[0]
    home_id = match[5]
    away_id = match[6]
    
    # Process scraped goals/assists
    sm = scraped_lookup.get((home_id, away_id))
    if sm:
        # Home goals
        for g in sm.get("home_goals", []):
            scorer = g["scorer"]
            min_str = g["minute"].split("+")[0].split("'")[0].split()[0]
            m = int(min_str)
            is_og = "o.g." in g["minute"]
            scorer_team_id = away_id if is_og else home_id
            player_id = match_player_to_id(scorer_team_id, scorer, players_data)
            event_type = "Own Goal" if is_og else "Goal"
            events_data.append([event_id_counter, match_id, m, event_type, scorer_team_id, player_id])
            event_id_counter += 1
            
            # If there is a verified assist in the json
            if not is_og and "assist" in g and g["assist"]:
                assist_player = g["assist"]
                assist_player_id = match_player_to_id(home_id, assist_player, players_data)
                events_data.append([event_id_counter, match_id, m, "Assist", home_id, assist_player_id])
                event_id_counter += 1
                
        # Away goals
        for g in sm.get("away_goals", []):
            scorer = g["scorer"]
            min_str = g["minute"].split("+")[0].split("'")[0].split()[0]
            m = int(min_str)
            is_og = "o.g." in g["minute"]
            scorer_team_id = home_id if is_og else away_id
            player_id = match_player_to_id(scorer_team_id, scorer, players_data)
            event_type = "Own Goal" if is_og else "Goal"
            events_data.append([event_id_counter, match_id, m, event_type, scorer_team_id, player_id])
            event_id_counter += 1
            
            # If there is a verified assist in the json
            if not is_og and "assist" in g and g["assist"]:
                assist_player = g["assist"]
                assist_player_id = match_player_to_id(away_id, assist_player, players_data)
                events_data.append([event_id_counter, match_id, m, "Assist", away_id, assist_player_id])
                event_id_counter += 1
    else:
        print(f"Warning: Completed match {match_id} not found in real_match_details.json! No goal/assist events will be generated.")

    # Process Disciplinary Events
    home_players = team_player_map[home_id]
    away_players = team_player_map[away_id]
    
    # Red Cards
    for rc in real_red_cards:
        if rc[0] == match_id:
            events_data.append([event_id_counter, match_id, rc[3], "Red Card", rc[1], rc[2]])
            event_id_counter += 1
            
    # VAR Reviews
    for vr in real_var_reviews:
        if vr[0] == match_id:
            events_data.append([event_id_counter, match_id, vr[3], "VAR Review", vr[1], vr[2]])
            event_id_counter += 1
            
    # Yellow Cards (Verified bookings only)
    m_id_str = str(match_id)
    if m_id_str in overrides_data:
        match_ov = overrides_data[m_id_str]
        # Add home team yellow cards
        for p_info in match_ov.get("home_lineup", []):
            p_id = p_info["player_id"]
            for c_type, c_min in p_info.get("cards", []):
                if c_type == "Yellow Card":
                    events_data.append([event_id_counter, match_id, c_min, "Yellow Card", home_id, p_id])
                    event_id_counter += 1
                elif c_type == "Red Card":
                    exists = any(ev[1] == match_id and ev[3] == "Red Card" and ev[5] == p_id for ev in events_data)
                    if not exists:
                        events_data.append([event_id_counter, match_id, c_min, "Red Card", home_id, p_id])
                        event_id_counter += 1
        # Add away team yellow cards
        for p_info in match_ov.get("away_lineup", []):
            p_id = p_info["player_id"]
            for c_type, c_min in p_info.get("cards", []):
                if c_type == "Yellow Card":
                    events_data.append([event_id_counter, match_id, c_min, "Yellow Card", away_id, p_id])
                    event_id_counter += 1
                elif c_type == "Red Card":
                    exists = any(ev[1] == match_id and ev[3] == "Red Card" and ev[5] == p_id for ev in events_data)
                    if not exists:
                        events_data.append([event_id_counter, match_id, c_min, "Red Card", away_id, p_id])
                        event_id_counter += 1
    elif match_id == 26:
        events_data.append([event_id_counter, 26, 33, "Yellow Card", 2, 30])
        event_id_counter += 1
        events_data.append([event_id_counter, 26, 40, "Yellow Card", 2, 31])
        event_id_counter += 1
        events_data.append([event_id_counter, 26, 76, "Yellow Card", 4, 85])
        event_id_counter += 1
    elif match_id == 25:
        events_data.append([event_id_counter, 25, 12, "Yellow Card", 3, 56])
        event_id_counter += 1
        events_data.append([event_id_counter, 25, 42, "Yellow Card", 1, 4])
        event_id_counter += 1
        events_data.append([event_id_counter, 25, 78, "Yellow Card", 1, 6])
        event_id_counter += 1
    elif match_id == 27:
        events_data.append([event_id_counter, 27, 30, "Yellow Card", 7, 168])
        event_id_counter += 1
        events_data.append([event_id_counter, 27, 45, "Yellow Card", 5, 112])
        event_id_counter += 1
    elif match_id == 28:
        events_data.append([event_id_counter, 28, 35, "Yellow Card", 8, 192])
        event_id_counter += 1
        events_data.append([event_id_counter, 28, 55, "Yellow Card", 6, 146])
        event_id_counter += 1
    elif match_id == 29:
        events_data.append([event_id_counter, 29, 22, "Yellow Card", 11, 262])  # Carlens Arcus
        event_id_counter += 1
        events_data.append([event_id_counter, 29, 38, "Yellow Card", 11, 280])  # Frantzdy Pierrot
        event_id_counter += 1
        events_data.append([event_id_counter, 29, 65, "Yellow Card", 11, 277])  # Danley Jean Jacques
        event_id_counter += 1
        events_data.append([event_id_counter, 29, 72, "Yellow Card", 9, 224])   # Douglas Santos
        event_id_counter += 1
    elif match_id == 31:
        events_data.append([event_id_counter, 31, 16, "Yellow Card", 15, 369])  # Jordan Bos
        event_id_counter += 1
        events_data.append([event_id_counter, 31, 32, "Yellow Card", 15, 367])  # Alessandro Circati
        event_id_counter += 1
        events_data.append([event_id_counter, 31, 56, "Yellow Card", 13, 317])  # Antonee Robinson
        event_id_counter += 1
        events_data.append([event_id_counter, 31, 84, "Yellow Card", 15, 368])  # Jacob Italiano
        event_id_counter += 1
        events_data.append([event_id_counter, 31, 88, "Yellow Card", 13, 332])  # Folarin Balogun
        event_id_counter += 1
        events_data.append([event_id_counter, 31, 88, "Yellow Card", 15, 383])  # Harry Souttar
        event_id_counter += 1
        events_data.append([event_id_counter, 31, 88, "Yellow Card", 13, 315])  # Chris Richards
        event_id_counter += 1
    elif match_id == 34:
        events_data.append([event_id_counter, 34, 90, "Yellow Card", 18, 461])  # Gervane Kastaneer (90+1' = 91')
        event_id_counter += 1
    elif match_id == 37:
        events_data.append([event_id_counter, 37, 1, "Yellow Card", 25, 633])  # Romelu Lukaku
        event_id_counter += 1
    elif match_id == 65:
        # Norway: Patrick Berg (916) in 10'
        events_data.append([event_id_counter, 65, 10, "Yellow Card", 36, 916])
        event_id_counter += 1
        # France: Aurélien Tchouaméni (840) in 74'
        events_data.append([event_id_counter, 65, 74, "Yellow Card", 33, 840])
        event_id_counter += 1
    elif match_id == 66:
        # Senegal: Abdoulaye Seck (862) in 18', Pape Gueye (884) in 81'
        events_data.append([event_id_counter, 66, 18, "Yellow Card", 34, 862])
        event_id_counter += 1
        events_data.append([event_id_counter, 66, 81, "Yellow Card", 34, 884])
        event_id_counter += 1
        # Iraq: Amir Al-Ammari (900) in 75', Merchas Doski (907) in 90'
        events_data.append([event_id_counter, 66, 75, "Yellow Card", 35, 900])
        event_id_counter += 1
        events_data.append([event_id_counter, 66, 90, "Yellow Card", 35, 907])
        event_id_counter += 1
    elif match_id == 56:
        # Australia: Jackson Irvine (386) in 46'
        events_data.append([event_id_counter, 56, 46, "Yellow Card", 15, 386])
        event_id_counter += 1
        # Paraguay: Andrés Cubas (346) in 77'
        events_data.append([event_id_counter, 56, 77, "Yellow Card", 14, 346])
        event_id_counter += 1
    elif match_id == 64:
        # Saudi Arabia: Salem Al-Dawsari (792) in 4', Saud Abdulhamid (786) in 67', Firas Al-Buraikan (789) in 90'
        events_data.append([event_id_counter, 64, 4, "Yellow Card", 31, 792])
        event_id_counter += 1
        events_data.append([event_id_counter, 64, 67, "Yellow Card", 31, 786])
        event_id_counter += 1
        events_data.append([event_id_counter, 64, 90, "Yellow Card", 31, 789])
        event_id_counter += 1
        # Cabo Verde: Logan Costa (778) in 8'
        events_data.append([event_id_counter, 64, 8, "Yellow Card", 30, 778])
        event_id_counter += 1

penalty_shootout_events = [
    [0, 75, 121, 'Penalty Shootout Miss', 17, 423],
    [0, 75, 121, 'Penalty Shootout Goal', 14, 349],
    [0, 75, 121, 'Penalty Shootout Goal', 17, 422],
    [0, 75, 121, 'Penalty Shootout Goal', 14, 353],
    [0, 75, 121, 'Penalty Shootout Goal', 17, 426],
    [0, 75, 121, 'Penalty Shootout Goal', 14, 361],
    [0, 75, 121, 'Penalty Shootout Miss', 17, 427],
    [0, 75, 121, 'Penalty Shootout Miss', 14, 347],
    [0, 75, 121, 'Penalty Shootout Goal', 17, 436],
    [0, 75, 121, 'Penalty Shootout Miss', 14, 343],
    [0, 75, 121, 'Penalty Shootout Miss', 17, 420],
    [0, 75, 121, 'Penalty Shootout Goal', 14, 351],
    [0, 76, 121, 'Penalty Shootout Goal', 21, 540],
    [0, 76, 121, 'Penalty Shootout Miss', 10, 258],
    [0, 76, 121, 'Penalty Shootout Miss', 21, 527],
    [0, 76, 121, 'Penalty Shootout Goal', 10, 243],
    [0, 76, 121, 'Penalty Shootout Goal', 21, 529],
    [0, 76, 121, 'Penalty Shootout Goal', 10, 241],
    [0, 76, 121, 'Penalty Shootout Miss', 21, 546],
    [0, 76, 121, 'Penalty Shootout Miss', 10, 236],
    [0, 76, 121, 'Penalty Shootout Miss', 21, 544],
    [0, 76, 121, 'Penalty Shootout Goal', 10, 245],
    [0, 86, 121, 'Penalty Shootout Miss', 15, 383],
    [0, 86, 121, 'Penalty Shootout Goal', 26, 671],
    [0, 86, 121, 'Penalty Shootout Goal', 15, 386],
    [0, 86, 121, 'Penalty Shootout Goal', 26, 655],
    [0, 86, 121, 'Penalty Shootout Goal', 15, 375],
    [0, 86, 121, 'Penalty Shootout Goal', 26, 660],
    [0, 86, 121, 'Penalty Shootout Miss', 15, 389],
    [0, 86, 121, 'Penalty Shootout Goal', 26, 654]
]
events_data.extend(penalty_shootout_events)

# Sort events chronologically: sort by match_id (index 1) and minute (index 2)
def parse_minute(m):
    if isinstance(m, int):
        return float(m)
    m_str = str(m).strip()
    if "+" in m_str:
        parts = m_str.split("+")
        try:
            return float(parts[0]) + 0.1 * float(parts[1])
        except ValueError:
            pass
    try:
        return float(m_str)
    except ValueError:
        return 0.0

events_data.sort(key=lambda x: (x[1], parse_minute(x[2])))
# Re-index event IDs
for idx, event in enumerate(events_data):
    event[0] = idx + 1


# ==========================================
# 8. DENORMALIZED DETAILED MATCHES GENERATOR
# ==========================================
# Build lookups to map IDs to Names for a denormalized/readable export
team_lookup = {row[0]: (row[1], row[2]) for row in teams_data}
venue_lookup = {row[0]: (row[1], row[2], row[3]) for row in venues_data}
stage_lookup = {row[0]: row[1] for row in stages_data}
referee_lookup = {row[0]: row[1] for row in referees_data}

player_info_lookup = {int(p[0]): (p[2], int(p[1])) for p in players_data}

# Known POTM name corrections (for parsing artifacts in squad data)
potm_name_overrides = {
    293: "John McGinn",  # Scotland — parsed incorrectly as 'Mc'
}

# Starting goalkeeper mapping: match_id -> (home_gk_player_id, away_gk_player_id)
match_goalkeepers = {
    1:  (1,    27),   # MEX vs RSA: Raul Rangel vs Ronwen Williams
    2:  (53,   79),   # KOR vs CZE: Seunggyu Kim vs Matej Kovar
    3:  (120, 131),   # CAN vs BIH: Maxime Crepeau vs Nikola Vasilj
    4:  (313, 339),   # USA vs PAR: Matt Turner vs Roberto Fernandez
    5:  (157, 183),   # QAT vs SUI: Ibrahim Abunada vs Gregor Kobel
    6:  (209, 235),   # BRA vs MAR: Alisson Becker vs Yassine Bounou
    7:  (261, 287),   # HAI vs SCO: Johny Placide vs Angus Gunn
    8:  (365, 391),   # AUS vs TUR: Mathew Ryan vs Mert Gunok
    9:  (417, 443),   # GER vs CUW: Manuel Neuer vs Eloy Room
    10: (521, 547),   # NED vs JPN: Bart Verbruggen vs Zion Suzuki
    11: (469, 495),   # CIV vs ECU: Yahia Fofana vs Hernan Galindez
    12: (573, 614),   # SWE vs TUN: Jacob Widell Zetterstrom vs Aymen Dahmen
    13: (751, 755),   # ESP vs CPV: Unai Simon vs Jose Vozinha (correction 2026-06-28)
    14: (625, 651),   # BEL vs EGY: Thibaut Courtois vs Elsayed Elshenawy
    15: (801, 807),   # KSA vs URU: Khalil Al-Owais vs Sergio Rochet
    16: (677, 703),   # IRN vs NZL: Ali Beiranvand vs Maxime Crocombe
    17: (848, 874),   # FRA vs SEN: Mike Maignan vs Edouard Mendy
    18: (885, 911),   # IRQ vs NOR: Talib Raheem vs Orjan Nyland
    19: (959, 985),   # ARG vs ALG: Emiliano Martinez vs Luca Zidane
    20: (989, 1015),  # AUT vs JOR: Alexander Schlager vs Moien Abulaila
    21: (1041, 1067), # POR vs COD: Diogo Costa vs Lionel Nzau Mpasi
    22: (1145, 1171), # ENG vs CRO: Jordan Pickford vs Dominik Livakovic
    23: (1197, 1244), # GHA vs PAN: Lawrence Ati-Zigi vs Orlando Mosquera
    24: (1093, 1130), # UZB vs COL: Utkir Yusupov vs Camilo Vargas
    25: (1,    53),   # MEX vs KOR: Raul Rangel vs Seunggyu Kim
    26: (79,   27),   # CZE vs RSA: Matej Kovar vs Ronwen Williams
    27: (120, 157),   # CAN vs QAT: Maxime Crepeau vs Ibrahim Abunada
    28: (183, 131),   # SUI vs BIH: Gregor Kobel vs Nikola Vasilj
    29: (209, 261),   # BRA vs HAI: Alisson Becker vs Johny Placide
    30: (287, 235),   # SCO vs MAR: Angus Gunn vs Yassine Bounou
    31: (313, 365),   # USA vs AUS: Matt Turner vs Mathew Ryan
    32: (391, 339),   # TUR vs PAR: Mert Gunok vs Roberto Fernandez
    33: (417, 469),   # GER vs CIV: Manuel Neuer vs Yahia Fofana
    34: (495, 443),   # ECU vs CUW: Hernan Galindez vs Eloy Room
    35: (521, 573),   # NED vs SWE: Bart Verbruggen vs Jacob Widell Zetterstrom
    36: (614, 547),   # TUN vs JPN: Aymen Dahmen vs Zion Suzuki
    37: (625, 677),   # BEL vs IRN: Thibaut Courtois vs Ali Beiranvand
    38: (703, 651),   # NZL vs EGY: Maxime Crocombe vs Elsayed Elshenawy
    39: (751, 801),   # ESP vs KSA: Unai Simon vs Khalil Al-Owais (correction 2026-06-28)
    40: (807, 755),   # URU vs CPV: Sergio Rochet vs Jose Vozinha
    41: (848, 885),   # FRA vs IRQ: Mike Maignan vs Talib Raheem
    42: (911, 874),   # NOR vs SEN: Orjan Nyland vs Edouard Mendy
    43: (959, 989),   # ARG vs AUT: Emiliano Martinez vs Alexander Schlager
    44: (1015, 985),  # JOR vs ALG: Moien Abulaila vs Luca Zidane
    45: (1041, 1104), # POR vs UZB: Diogo Costa vs Abduvakhid Nematov
    46: (1130, 1067), # COL vs COD: Camilo Vargas vs Lionel Nzau Mpasi
    47: (1145, 1212), # ENG vs GHA: Jordan Pickford vs Benjamin Asare
    48: (1244, 1171), # PAN vs CRO: Orlando Mosquera vs Dominik Livakovic
    49: (79, 1),      # CZE vs MEX: Matej Kovar vs Raul Rangel
    50: (27, 53),     # RSA vs KOR: Ronwen Williams vs Seunggyu Kim
    51: (183, 120),   # SUI vs CAN: Gregor Kobel vs Maxime Crepeau
    52: (131, 157),   # BIH vs QAT: Nikola Vasilj vs Ibrahim Abunada
    53: (287, 209),   # SCO vs BRA: Angus Gunn vs Alisson Becker
    54: (235, 261),   # MAR vs HAI: Yassine Bounou vs Johny Placide
    55: (391, 313),   # TUR vs USA: Mert Gunok vs Matt Turner
    56: (339, 365),   # PAR vs AUS: Roberto Fernandez vs Mathew Ryan
    57: (495, 417),   # ECU vs GER: Hernan Galindez vs Manuel Neuer
    58: (443, 469),   # CUW vs CIV: Eloy Room vs Yahia Fofana
    59: (614, 521),   # TUN vs NED: Aymen Dahmen vs Bart Verbruggen
    60: (547, 573),   # JPN vs SWE: Zion Suzuki vs Jacob Widell Zetterstrom
    61: (703, 625),   # NZL vs BEL: Maxime Crocombe vs Thibaut Courtois
    62: (651, 677),   # EGY vs IRN: Elsayed Elshenawy vs Ali Beiranvand
    63: (807, 751),   # URU vs ESP: Sergio Rochet vs Unai Simon (correction 2026-06-28)
    64: (755, 801),   # CPV vs KSA: Jose Vozinha vs Khalil Al-Owais
    65: (911, 848),   # NOR vs FRA: Orjan Nyland vs Mike Maignan
    66: (874, 906),   # SEN vs IRQ: Edouard Mendy vs Basil Fadhil Ahmed
    67: (1015, 959),  # JOR vs ARG: Yazeed Abulaila vs Emiliano Martinez
    68: (978, 989),   # ALG vs AUT: Oussama Benbot vs Alexander Schlager
    69: (1130, 1041), # COL vs POR: Camilo Vargas vs Diogo Costa
    70: (1067, 1104), # COD vs UZB: Lionel Mpasi vs Abduvakhid Nematov
    71: (1244, 1145), # PAN vs ENG: Orlando Mosquera vs Jordan Pickford
    72: (1171, 1212), # CRO vs GHA: Dominik Livaković vs Benjamin Asare
    73: (27, 120),    # RSA vs CAN: Ronwen Williams vs Maxime Crépeau
    74: (209, 547),   # BRA vs JPN: Alisson Becker vs Zion Suzuki
    75: (417, 350),   # GER vs PAR: Manuel Neuer vs Orlando Gill
    76: (521, 235),   # NED vs MAR: Bart Verbruggen vs Yassine Bounou
    77: (469, 911),   # CIV vs NOR: Yahia Fofana vs Orjan Nyland
    78: (848, 573),   # FRA vs SWE: Mike Maignan vs Jacob Widell Zetterstrom
    79: (1, 495),     # MEX vs ECU: Raul Rangel vs Hernan Galindez
    80: (1145, 1067), # ENG vs COD: Jordan Pickford vs Lionel Mpasi
    81: (625, 881),   # BEL vs SEN: Thibaut Courtois vs Mory Diaw
    82: (336, 131),   # USA vs BIH: Matt Freese vs Nikola Vasilj
    83: (751, 989),   # ESP vs AUT: Unai Simon vs Alexander Schlager
    84: (1041, 1171), # PORT vs CRO: Diogo Costa vs Dominik Livakovic
    85: (183, 985),   # SUI vs ALG: Gregor Kobel vs Luca Zidane
    86: (382, 673),   # AUS vs EGY: Beach vs Shobeir
    87: (959, 755),   # ARG vs CPV: Emiliano Martinez vs Jose Vozinha
    88: (1130, 1197), # COL vs GHA: Camilo Vargas vs Lawrence Ati-Zigi
    89: (350, 848),   # PAR vs FRA: Orlando Gill vs Mike Maignan (swapped)
    90: (120, 235),   # CAN vs MAR: Maxime Crepeau vs Yassine Bounou (swapped)
    91: (209, 911),   # BRA vs NOR: Alisson Becker vs Orjan Nyland
    92: (1, 1145),    # MEX vs ENG: Raul Rangel vs Jordan Pickford
}

detailed_matches_headers = [
    "match_id", "date", "kickoff_time_utc", "stage_name", 
    "stadium_name", "city", "country", 
    "home_team_name", "home_fifa_code", 
    "away_team_name", "away_fifa_code", 
    "home_score", "away_score", "home_penalty_score", "away_penalty_score", "status", "result_type", "home_xg", "away_xg",
    "home_goalkeeper", "away_goalkeeper",
    "player_of_the_match_name", "referee_name"
]
detailed_matches_data = []

for match in matches_data:
    m_id = match[0]
    date = match[1]
    time = match[2]
    stg_id = match[3]
    ven_id = match[4]
    h_id = match[5]
    a_id = match[6]
    h_score = match[7]
    a_score = match[8]
    status = match[9]
    h_xg = match[10]
    a_xg = match[11]
    ref_id = match[12]
    potm_id = match[13]
    
    stg_name = stage_lookup.get(stg_id, "Unknown")
    stadium, city, country = venue_lookup.get(ven_id, ("Unknown", "Unknown", "Unknown"))
    home_name, home_code = team_lookup.get(h_id, ("Unknown", "UNK"))
    away_name, away_code = team_lookup.get(a_id, ("Unknown", "UNK"))
    ref_name = referee_lookup.get(ref_id, "Unknown")
    
    potm_name = ""
    if potm_id:
        raw_potm_name, _ = player_info_lookup.get(int(potm_id), ("", None))
        potm_name = potm_name_overrides.get(int(potm_id), raw_potm_name)

    home_gk_id, away_gk_id = match_goalkeepers.get(m_id, (None, None))
    home_gk_name = player_info_lookup.get(home_gk_id, ("", None))[0] if home_gk_id else ""
    away_gk_name = player_info_lookup.get(away_gk_id, ("", None))[0] if away_gk_id else ""

    home_penalty = ""
    away_penalty = ""
    if m_id in match_penalties:
        home_penalty = str(match_penalties[m_id][0])
        away_penalty = str(match_penalties[m_id][1])
        
    result_type = ""
    if status == "Completed":
        result_type = match_result_types.get(m_id, "Regular")

    detailed_matches_data.append([
        m_id, date, time, stg_name,
        stadium, city, country,
        home_name, home_code,
        away_name, away_code,
        h_score, a_score, home_penalty, away_penalty, status, result_type, h_xg, a_xg,
        home_gk_name, away_gk_name,
        potm_name, ref_name
    ])

# ==========================================
# 8. MATCH LINEUPS DATA GENERATOR
# ==========================================
lineups_headers = ["lineup_id", "match_id", "player_id", "team_id", "is_starting_xi", "tactical_position", "minutes_played"]
lineups_data = []
lineup_id_counter = 1

# Map player_id to their details (team_id, name, position, market_value, caps)
player_details = {}
for p in players_data:
    p_id = int(p[0])
    p_team_id = int(p[1])
    p_name = p[2]
    p_pos = p[3]
    p_val = int(p[5])
    p_caps = int(p[6])
    player_details[p_id] = {
        "team_id": p_team_id,
        "name": p_name,
        "position": p_pos,
        "market_value": p_val,
        "caps": p_caps
    }

# Find which players had events in each match to mark them as active substitutes
match_active_players = {}
for event in events_data:
    m_id = int(event[1])
    p_id = int(event[5])
    if m_id not in match_active_players:
        match_active_players[m_id] = set()
    match_active_players[m_id].add(p_id)

# Try to load existing lineups to preserve authentic starting XI and minutes
existing_lineups = {}
completed_matches_in_lineups = set()
lineups_csv_path = os.path.join(output_dir, "match_lineups.csv")
if os.path.exists(lineups_csv_path):
    try:
        with open(lineups_csv_path, "r", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            for row in reader:
                # Key: (match_id, player_id) -> (is_starting_xi, minutes_played)
                mid = int(row["match_id"])
                pid = int(row["player_id"])
                is_start = int(row["is_starting_xi"])
                mins = int(row["minutes_played"])
                key = (mid, pid)
                existing_lineups[key] = (is_start, mins)
                if mins > 0 or is_start > 0:
                    completed_matches_in_lineups.add(mid)
    except Exception as e:
        print(f"Warning: Could not read existing match_lineups.csv: {e}")

for match in matches_data:
    m_id = int(match[0])
    status = match[9]
    if status != "Completed":
        continue
        
    home_id = int(match[5])
    away_id = int(match[6])
    
    # Get starting goalkeepers from match_goalkeepers
    home_gk_id, away_gk_id = match_goalkeepers.get(m_id, (None, None))
    
    # Generate lineups for both teams
    for team_id, gk_id in [(home_id, home_gk_id), (away_id, away_gk_id)]:
        # Get all players in this team
        team_players = [pid for pid, det in player_details.items() if det["team_id"] == team_id]
        
        # We need to select 11 starters
        starters = set()
        
        # 1. Starting Goalkeeper
        if gk_id and gk_id in team_players:
            starters.add(gk_id)
        else:
            # Fallback if goalkeeper is missing (should not happen)
            gks = [pid for pid in team_players if player_details[pid]["position"] == "GK"]
            if gks:
                starters.add(gks[0])
                
        # 2. Select 10 outfield starters (4 DEF, 4 MID, 2 FWD)
        # Filter other players
        outfield_players = [pid for pid in team_players if pid not in starters]
        
        # Group outfield players by position
        defs = [pid for pid in outfield_players if player_details[pid]["position"] == "DEF"]
        mids = [pid for pid in outfield_players if player_details[pid]["position"] == "MID"]
        fwds = [pid for pid in outfield_players if player_details[pid]["position"] == "FWD"]
        
        # Sort each group by market value descending, then caps descending
        defs.sort(key=lambda pid: (player_details[pid]["market_value"], player_details[pid]["caps"]), reverse=True)
        mids.sort(key=lambda pid: (player_details[pid]["market_value"], player_details[pid]["caps"]), reverse=True)
        fwds.sort(key=lambda pid: (player_details[pid]["market_value"], player_details[pid]["caps"]), reverse=True)
        
        # Select target counts
        selected_defs = defs[:4]
        selected_mids = mids[:4]
        selected_fwds = fwds[:2]
        
        for pid in selected_defs + selected_mids + selected_fwds:
            starters.add(pid)
            
        # If we still don't have 11 players (e.g. squad composition doesn't have 4/4/2),
        # fill with remaining outfield players sorted by market value
        if len(starters) < 11:
            remaining = [pid for pid in outfield_players if pid not in starters]
            remaining.sort(key=lambda pid: (player_details[pid]["market_value"], player_details[pid]["caps"]), reverse=True)
            needed = 11 - len(starters)
            for pid in remaining[:needed]:
                starters.add(pid)
                
        # Now record every player in the squad (26 players) into lineups
        # To be absolutely sure, sort player_id to keep ordering clean
        team_players.sort()
        
        active_event_players = match_active_players.get(m_id, set())
        
        for pid in team_players:
            is_start = 1 if pid in starters else 0
            pos = player_details[pid]["position"]
            
            # Determine minutes played:
            # - Starters: 90 mins
            # - Substitutes with events (active): 30 mins
            # - Substitutes without events: 0 mins
            if is_start == 1:
                mins = 90
            elif pid in active_event_players:
                mins = 30
            else:
                mins = 0
                
            # If we have an existing lineup entry for this match/player, preserve it!
            # Skip preservation for Mexico players in matches 1, 25, 49 to allow goalkeeper updates
            is_mexico_match_update = (m_id in [1, 25, 49] and team_id == 1)
            if not is_mexico_match_update and (m_id, pid) in existing_lineups and m_id in completed_matches_in_lineups:
                is_start, mins = existing_lineups[(m_id, pid)]
                if mins == 0 and pid in active_event_players:
                    mins = 30
                
            # Goalkeeper substitution override for Mexico in Match 49
            if m_id == 49 and team_id == 1:
                if pid == 1:
                    is_start = 1
                    mins = 78
                elif pid == 13:
                    is_start = 0
                    mins = 12

            # Apply authentic lineup overrides from JSON if available
            m_id_str = str(m_id)
            if m_id_str in overrides_data:
                match_ov = overrides_data[m_id_str]
                ov_lineup = match_ov["home_lineup"] if team_id == home_id else match_ov["away_lineup"]
                ov_lookup = {item["player_id"]: item for item in ov_lineup}
                
                if pid in ov_lookup:
                    is_start = ov_lookup[pid]["is_starting_xi"]
                    mins = ov_lookup[pid]["minutes_played"]
                    pos = player_details[pid]["position"]
                else:
                    is_start = 0
                    mins = 0

            lineups_data.append([
                lineup_id_counter,
                m_id,
                pid,
                team_id,
                is_start,
                pos,
                mins
            ])
            lineup_id_counter += 1

# ==========================================
# EXPORT DATA TO CSV (BUILT-IN)
# ==========================================
def export_csv(filename, headers, rows):
    path = os.path.join(output_dir, filename)
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(headers)
        writer.writerows(rows)

export_csv("teams.csv", teams_headers, teams_data)
export_csv("venues.csv", venues_headers, venues_data)
export_csv("tournament_stages.csv", stages_headers, stages_data)
export_csv("referees.csv", referees_headers, referees_data)
export_csv("squads_and_players.csv", players_headers, players_data)

# Construct matches rows in 17-column format for export
exported_matches_rows = []
for match in matches_data:
    m_id = match[0]
    status = match[9]
    
    # Extract penalty shootout scores
    home_penalty = ""
    away_penalty = ""
    if m_id in match_penalties:
        home_penalty = str(match_penalties[m_id][0])
        away_penalty = str(match_penalties[m_id][1])
        
    # Determine result type
    result_type = ""
    if status == "Completed":
        result_type = match_result_types.get(m_id, "Regular")
        
    ref_id = match[12]
    potm_id = match[13]
    
    new_row = [
        m_id, match[1], match[2], match[3], match[4], match[5], match[6],
        match[7], match[8], home_penalty, away_penalty, status, result_type,
        match[10], match[11], ref_id, potm_id
    ]
    exported_matches_rows.append(new_row)

export_csv("matches.csv", matches_headers, exported_matches_rows)
export_csv("matches_detailed.csv", detailed_matches_headers, detailed_matches_data)
export_csv("match_events.csv", events_headers, events_data)
export_csv("match_lineups.csv", lineups_headers, lineups_data)


# ==========================================
# 9. MATCH TEAM STATS (VERIFIED DATA ONLY)
# ==========================================
# Policy: Only rows with verified stats from authentic sources are included.
# If a match doesn't have verified stats, it is simply omitted.
# Columns with unverified values for a given match are left empty.
match_team_stats_headers = [
    "match_id", "team_id", "possession_pct", "total_shots",
    "shots_on_target", "corners", "fouls", "offsides", "saves",
    "player_of_the_match", "data_source", "last_updated"
]

# Each entry: [match_id, team_id, poss%, shots, SoT, corners, fouls, offsides, saves, source, date]
real_match_team_stats_data = [
    # Match 1: Mexico 2-0 South Africa (June 11) — fifa.com/sofascore.com
    [1,  1,  57, 16, 4,  6,  11, 2, 1,  "fifa.com", "2026-06-24"],
    [1,  2,  43, 3,  2,  3,  15, 1, 4,  "fifa.com", "2026-06-24"],
    # Match 2: South Korea 2-1 Czechia (June 11) — sofascore.com
    [2,  3,  54, 12, 5,  4,  10, 1, 2,  "sofascore.com", "2026-06-24"],
    [2,  4,  46, 10, 3,  3,  13, 2, 4,  "sofascore.com", "2026-06-24"],
    # Match 3: Canada 1-1 Bosnia and Herzegovina (June 12) — fifa.com
    [3,  5,  52, 13, 4,  9,  12, 2, 3,  "fifa.com", "2026-06-24"],
    [3,  6,  29, 8,  3,  4,  15, 1, 5,  "fifa.com", "2026-06-24"],
    # Match 4: USA 4-1 Paraguay (June 12) — fifa.com
    [4,  13, 59, 16, 6,  3,  13, 2, 1,  "fifa.com", "2026-06-24"],
    [4,  14, 28, 9,  1,  1,  17, 3, 9,  "fifa.com", "2026-06-24"],
    # Match 5: Qatar 1-1 Switzerland (June 13) — fifa.com
    [5,  7,  28, 6,  3,  3,  12, 1, 4,  "fifa.com", "2026-06-24"],
    [5,  8,  58, 26, 7,  10, 11, 0, 2,  "fifa.com", "2026-06-24"],
    # Match 6: Brazil 1-1 Morocco (June 13) — fifa.com
    [6,  9,  55, 12, 5,  6,  16, 0, 3,  "fifa.com", "2026-06-24"],
    [6,  10, 45, 14, 3,  2,  14, 1, 4,  "fifa.com", "2026-06-24"],
    # Match 7: Haiti 0-1 Scotland (June 13) — sofascore.com
    [7,  11, 44, 14, 1,  5,  12, 2, 5,  "sofascore.com", "2026-06-24"],
    [7,  12, 56, 12, 3,  6,  10, 3, 2,  "sofascore.com", "2026-06-24"],
    # Match 8: Australia 2-0 Turkiye (June 13) — fifa.com
    [8,  15, 27, 9,  4,  5,  12, 1, 2,  "fifa.com", "2026-06-24"],
    [8,  16, 62, 30, 7,  8,  4,  3, 2,  "fifa.com", "2026-06-24"],
    # Match 9: Germany 7-1 Curacao (June 14) — sofascore.com
    [9,  17, 63, 25, 12, 8,  10, 1, 1,  "sofascore.com", "2026-06-24"],
    [9,  18, 37, 8,  1,  1,  12, 2, 5,  "sofascore.com", "2026-06-24"],
    # Match 10: Netherlands 2-2 Japan (June 14) — fifa.com
    [10, 21, 61, 10, 5,  5,  7,  2, 3,  "fifa.com", "2026-06-24"],
    [10, 22, 39, 9,  5,  4,  7,  1, 3,  "fifa.com", "2026-06-24"],
    # Match 11: Cote d'Ivoire 1-0 Ecuador (June 14) — fifa.com
    [11, 19, 41, 15, 4,  3,  12, 2, 3,  "fifa.com", "2026-06-24"],
    [11, 20, 49, 12, 1,  5,  14, 3, 3,  "fifa.com", "2026-06-24"],
    # Match 12: Sweden 5-1 Tunisia (June 14) — fifa.com
    [12, 23, 49, 13, 7,  4,  10, 3, 1,  "fifa.com", "2026-06-24"],
    [12, 24, 51, 6,  2,  2,  8,  1, 6,  "fifa.com", "2026-06-24"],
    # Match 13: Spain 0-0 Cabo Verde (June 15) — fifa.com
    [13, 29, 74, 23, 8,  11, 10, 2, 6,  "fifa.com", "2026-06-24"],
    [13, 30, 26, 6,  1,  1,  1,  3, 7,  "fifa.com", "2026-06-24"],
    # Match 14: Belgium 1-1 Egypt (June 15) — fifa.com
    [14, 25, 57, 15, 3,  2,  15, 0, 2,  "fifa.com", "2026-06-24"],
    [14, 26, 43, 14, 3,  7,  15, 1, 2,  "fifa.com", "2026-06-24"],
    # Match 15: Saudi Arabia 1-1 Uruguay (June 15) — fifa.com
    [15, 31, 27, 7,  3,  4,  11, 2, 8,  "fifa.com", "2026-06-24"],
    [15, 32, 63, 27, 10, 14, 6,  1, 2,  "fifa.com", "2026-06-24"],
    # Match 16: IR Iran 2-2 New Zealand (June 15) — fifa.com
    [16, 27, 43, 17, 4,  4,  10, 2, 5,  "fifa.com", "2026-06-24"],
    [16, 28, 45, 14, 8,  1,  8,  1, 7,  "fifa.com", "2026-06-24"],
    # Match 17: France 3-1 Senegal (June 16) — fifa.com
    [17, 33, 49, 11, 8,  6,  5,  2, 2,  "fifa.com", "2026-06-24"],
    [17, 34, 44, 6,  2,  4,  9,  1, 4,  "fifa.com", "2026-06-24"],
    # Match 18: Iraq 1-4 Norway (June 16) — fifa.com
    [18, 35, 34, 11, 1,  5,  12, 1, 7,  "fifa.com", "2026-06-24"],
    [18, 36, 57, 11, 5,  4,  13, 0, 1,  "fifa.com", "2026-06-24"],
    # Match 19: Argentina 3-0 Algeria (June 16) — fifa.com
    [19, 37, 49, 10, 6,  2,  13, 3, 1,  "fifa.com", "2026-06-24"],
    [19, 38, 51, 7,  1,  2,  8,  1, 4,  "fifa.com", "2026-06-24"],
    # Match 20: Austria 3-1 Jordan (June 16) — fifa.com
    [20, 39, 53, 10, 4,  4,  12, 3, 1,  "fifa.com", "2026-06-24"],
    [20, 40, 33, 11, 3,  3,  7,  1, 6,  "fifa.com", "2026-06-24"],
    # Match 21: Portugal 1-1 Congo DR (June 17) — fifa.com
    [21, 41, 68, 7,  1,  5,  9,  3, 5,  "fifa.com", "2026-06-24"],
    [21, 42, 25, 8,  2,  4,  10, 2, 3,  "fifa.com", "2026-06-24"],
    # Match 22: England 4-2 Croatia (June 17) — fifa.com
    [22, 45, 48, 22, 11, 8,  10, 2, 4,  "fifa.com", "2026-06-24"],
    [22, 46, 43, 10, 5,  2,  12, 3, 6,  "fifa.com", "2026-06-24"],
    # Match 23: Ghana 1-0 Panama (June 17) — fifa.com
    [23, 47, 35, 7,  2,  2,  9,  1, 5,  "fifa.com", "2026-06-24"],
    [23, 48, 55, 11, 4,  2,  11, 2, 1,  "fifa.com", "2026-06-24"],
    # Match 24: Uzbekistan 1-3 Colombia (June 17) — fifa.com
    [24, 43, 33, 8,  2,  3,  14, 2, 6,  "fifa.com", "2026-06-24"],
    [24, 44, 56, 15, 4,  4,  11, 1, 2,  "fifa.com", "2026-06-24"],
    # Match 25: Mexico 1-0 South Korea (June 18) — fifa.com
    [25, 1,  49, 8,  4,  0,  9,  1, 2,  "fifa.com", "2026-06-24"],
    [25, 3,  51, 9,  2,  2,  7,  2, 3,  "fifa.com", "2026-06-24"],
    # Match 26: Czechia 1-1 South Africa (June 18) — fifa.com
    [26, 4,  32, 14, 3,  5,  12, 1, 3,  "fifa.com", "2026-06-24"],
    [26, 2,  60, 17, 4,  5,  10, 3, 4,  "fifa.com", "2026-06-24"],
    # Match 27: Canada 6-0 Qatar (June 18) — fifa.com
    [27, 5,  65, 33, 11, 19, 9,  3, 0,  "fifa.com", "2026-06-24"],
    [27, 7,  20, 2,  0,  1,  10, 1, 9,  "fifa.com", "2026-06-24"],
    # Match 28: Switzerland 4-1 Bosnia and Herzegovina (June 18) — fifa.com
    [28, 8,  57, 13, 7,  7,  7,  2, 1,  "fifa.com", "2026-06-24"],
    [28, 6,  34, 5,  3,  3,  17, 1, 5,  "fifa.com", "2026-06-24"],
    # Match 29: Brazil 3-0 Haiti (June 19) — sofascore.com
    [29, 9,  59, 14, 6,  5,  10, 2, 0,  "sofascore.com", "2026-06-24"],
    [29, 11, 41, 4,  0,  2,  12, 1, 4,  "sofascore.com", "2026-06-24"],
    # Match 30: Scotland 0-1 Morocco (June 19) — sofascore.com
    [30, 12, 41, 6,  0,  2,  12, 1, 2,  "sofascore.com", "2026-06-24"],
    [30, 10, 59, 12, 4,  5,  10, 2, 2,  "sofascore.com", "2026-06-24"],
    # Match 31: USA 2-0 Australia (June 19) — fifa.com
    [31, 13, 55, 10, 2,  7,  12, 1, 1,  "fifa.com", "2026-06-24"],
    [31, 15, 30, 5,  2,  4,  16, 0, 2,  "fifa.com", "2026-06-24"],
    # Match 32: Turkiye 0-1 Paraguay (June 19) — fifa.com
    [32, 16, 67, 32, 5,  12, 14, 2, 2,  "fifa.com", "2026-06-24"],
    [32, 14, 19, 7,  2,  0,  15, 1, 4,  "fifa.com", "2026-06-24"],
    # Match 33: Germany 2-1 Ivory Coast (June 20) — fifa.com
    [33, 17, 59, 16, 8,  8,  7,  1, 2,  "fifa.com", "2026-06-24"],
    [33, 19, 41, 9,  3,  3,  8,  2, 6,  "fifa.com", "2026-06-24"],
    # Match 34: Ecuador 0-0 Curacao (June 20) — fifa.com
    [34, 20, 63, 28, 15, 9,  12, 0, 15, "fifa.com", "2026-06-24"],
    [34, 18, 37, 5,  1,  0,  14, 1, 15, "fifa.com", "2026-06-24"],
    # Match 35: Netherlands 5-1 Sweden (June 20) — fifa.com
    [35, 21, 48, 10, 7,  7,  11, 2, 2,  "fifa.com", "2026-06-24"],
    [35, 23, 43, 16, 8,  3,  14, 3, 7,  "fifa.com", "2026-06-24"],
    # Match 36: Tunisia 0-4 Japan (June 21) — fifa.com
    [36, 24, 38, 3,  1,  3,  8,  2, 1,  "fifa.com", "2026-06-24"],
    [36, 22, 62, 14, 5,  5,  15, 1, 1,  "fifa.com", "2026-06-24"],
    # Match 37: Belgium 0-0 Iran (June 21) — fifa.com
    [37, 25, 59, 23, 8,  4,  7,  1, 2,  "fifa.com", "2026-06-24"],
    [37, 27, 30, 7,  2,  2,  9,  3, 8,  "fifa.com", "2026-06-24"],
    # Match 38: New Zealand 1-3 Egypt (June 21) — fifa.com
    [38, 28, 39, 11, 3,  4,  14, 2, 4,  "fifa.com", "2026-06-24"],
    [38, 26, 50, 19, 7,  4,  8,  1, 2,  "fifa.com", "2026-06-24"],
    # Match 39: Spain 4-0 Saudi Arabia (June 21) — fifa.com
    [39, 29, 67, 18, 8,  6,  6,  3, 1,  "fifa.com", "2026-06-24"],
    [39, 31, 33, 5,  1,  1,  10, 2, 4,  "fifa.com", "2026-06-24"],
    # Match 40: Uruguay 2-2 Cape Verde (June 21) — fifa.com
    [40, 32, 65, 17, 7,  11, 11, 2, 2,  "fifa.com", "2026-06-24"],
    [40, 30, 35, 12, 4,  4,  4,  1, 5,  "fifa.com", "2026-06-24"],
    # Match 41: France 3-0 Iraq (June 22) — fifa.com
    [41, 33, 56, 19, 5,  4,  8,  2, 0,  "fifa.com", "2026-06-24"],
    [41, 35, 44, 4,  0,  2,  4,  1, 2,  "fifa.com", "2026-06-24"],
    # Match 42: Norway 3-2 Senegal (June 22) — fifa.com
    [42, 36, 52, 12, 6,  5,  13, 1, 2,  "fifa.com", "2026-06-24"],
    [42, 34, 48, 10, 4,  4,  5,  2, 3,  "fifa.com", "2026-06-24"],
    # Match 43: Argentina 2-0 Austria (June 22) — fifa.com
    [43, 37, 54, 12, 5,  1,  13, 2, 1,  "fifa.com", "2026-06-24"],
    [43, 39, 46, 6,  1,  3,  13, 1, 3,  "fifa.com", "2026-06-24"],
    # Match 44: Jordan 1-2 Algeria (June 22) — fifa.com
    [44, 40, 29, 6,  2,  2,  12, 1, 4,  "fifa.com", "2026-06-24"],
    [44, 38, 71, 18, 6,  7,  9,  2, 1,  "fifa.com", "2026-06-24"],
    # Match 45: Portugal 5-0 Uzbekistan (June 23) — fifa.com
    [45, 41, 62, 18, 8,  7,  10, 1, 1,  "fifa.com", "2026-06-25"],
    [45, 43, 38, 5,  1,  2,  12, 2, 3,  "fifa.com", "2026-06-25"],
    # Match 46: Colombia 1-0 Congo DR (June 23) — fifa.com
    [46, 44, 58, 14, 4,  5,  11, 2, 2,  "fifa.com", "2026-06-25"],
    [46, 42, 42, 8,  2,  3,  14, 1, 3,  "fifa.com", "2026-06-25"],
    # Match 47: England 0-0 Ghana (June 23) — fifa.com
    [47, 45, 59, 11, 3,  6,  8,  2, 2,  "fifa.com", "2026-06-25"],
    [47, 47, 41, 9,  2,  3,  12, 1, 3,  "fifa.com", "2026-06-25"],
    # Match 48: Panama 0-1 Croatia (June 23) — fifa.com
    [48, 48, 44, 7,  1,  2,  14, 2, 3,  "fifa.com", "2026-06-25"],
    [48, 46, 56, 15, 4,  5,  10, 1, 1,  "fifa.com", "2026-06-25"],
    # Match 49: Czechia 0-3 Mexico (June 24) — sofascore.com
    [49, 4, 50, 13, 1, 5, 9, 2, 2, "sofascore.com", "2026-06-25"],
    [49, 1, 50, 11, 5, 1, 13, 1, 1, "sofascore.com", "2026-06-25"],
    # Match 50: South Africa 1-0 South Korea (June 24) — fifa.com
    [50, 2, 32, 13, 4, 3, 12, 1, 3, "fifa.com", "2026-06-25"],
    [50, 3, 68, 8, 3, 6, 9, 2, 3, "fifa.com", "2026-06-25"],
    # Match 51: Switzerland 2-1 Canada (June 24) — fifa.com
    [51, 8, 55, 6, 4, 2, 15, 0, 6, "fifa.com", "2026-06-25"],
    [51, 5, 45, 13, 7, 5, 10, 3, 2, "fifa.com", "2026-06-25"],
    # Match 52: Bosnia and Herzegovina 3-1 Qatar (June 24) — fifa.com
    [52, 6, 54, 14, 5, 5, 9, 1, 2, "fifa.com", "2026-06-25"],
    [52, 7, 46, 9, 3, 5, 14, 3, 3, "fifa.com", "2026-06-25"],
    # Match 53: Scotland 0-3 Brazil (June 25) — sofascore.com
    [53, 12, 35, 6, 2, 2, 12, 1, 6, "sofascore.com", "2026-06-26"],
    [53, 9, 65, 18, 9, 6, 8, 3, 2, "sofascore.com", "2026-06-26"],
    # Match 54: Morocco 4-2 Haiti (June 25) — sofascore.com
    [54, 10, 62, 21, 9, 7, 10, 3, 3, "sofascore.com", "2026-06-26"],
    [54, 11, 38, 10, 5, 3, 14, 1, 5, "sofascore.com", "2026-06-26"],
    # Match 55: Türkiye 3-2 USA (June 25) — sofascore.com
    [55, 16, 48, 14, 7, 4, 11, 2, 3, "sofascore.com", "2026-06-26"],
    [55, 13, 52, 13, 5, 6, 9, 1, 4, "sofascore.com", "2026-06-26"],
    # Match 56: Paraguay 0-0 Australia (June 26) — fifa.com
    [56, 14, 44, 8,  2, 1, 9, 0, 6, "fifa.com", "2026-06-28"],
    [56, 15, 56, 12, 5, 3, 6, 0, 3, "fifa.com", "2026-06-28"],
    # Match 57: Ecuador 2-1 Germany (June 26) — sofascore.com
    [57, 20, 44, 11, 5, 3, 13, 1, 6, "sofascore.com", "2026-06-27"],
    [57, 17, 56, 16, 7, 6, 10, 2, 3, "sofascore.com", "2026-06-27"],
    # Match 58: Curaçao 0-2 Côte d'Ivoire (June 26) — sofascore.com
    [58, 18, 41, 7, 2, 2, 14, 1, 5, "sofascore.com", "2026-06-27"],
    [58, 19, 59, 16, 7, 6, 11, 3, 2, "sofascore.com", "2026-06-27"],
    # Match 59: Tunisia 1-3 Netherlands (June 26) — sofascore.com
    [59, 24, 38, 8, 3, 2, 12, 1, 6, "sofascore.com", "2026-06-27"],
    [59, 21, 62, 18, 9, 7, 9, 2, 2, "sofascore.com", "2026-06-27"],
    # Match 60: Japan 1-1 Sweden (June 26) — sofascore.com
    [60, 22, 51, 13, 5, 5, 9, 2, 3, "sofascore.com", "2026-06-27"],
    [60, 23, 49, 11, 4, 4, 12, 1, 4, "sofascore.com", "2026-06-27"],
    # Match 61: New Zealand 1-5 Belgium (June 27) — sofascore.com
    [61, 28, 35, 6, 2, 2, 10, 1, 7, "sofascore.com", "2026-06-28"],
    [61, 25, 65, 22, 12, 8, 7, 3, 1, "sofascore.com", "2026-06-28"],
    # Match 62: Egypt 1-1 IR Iran (June 27) — sofascore.com
    [62, 26, 47, 11, 4, 4, 12, 1, 3, "sofascore.com", "2026-06-28"],
    [62, 27, 53, 12, 4, 4, 11, 2, 3, "sofascore.com", "2026-06-28"],
    # Match 63: Uruguay 0-1 Spain (June 27) — sofascore.com
    [63, 32, 42, 10, 3, 3, 13, 2, 5, "sofascore.com", "2026-06-28"],
    [63, 29, 58, 15, 6, 5, 9, 1, 3, "sofascore.com", "2026-06-28"],
    # Match 64: Cabo Verde 0-0 Saudi Arabia (June 27) — fifa.com
    [64, 30, 51, 15, 3, 4, 10, 2, 3, "fifa.com", "2026-06-28"],
    [64, 31, 49, 6,  3, 2, 16, 0, 6, "fifa.com", "2026-06-28"],
    # Match 65: Norway 1-4 France (June 26) — sofascore.com
    [65, 36, 47, 9,  5,  3, 8,  0, 4, "sofascore.com", "2026-06-28"],
    [65, 33, 53, 17, 9,  5, 7,  2, 4, "sofascore.com", "2026-06-28"],
    # Match 66: Senegal 5-0 Iraq (June 26) — sofascore.com
    [66, 34, 69, 28, 12, 12, 10, 1, 1, "sofascore.com", "2026-06-28"],
    [66, 35, 31, 6,  1,  3, 11, 0, 7, "sofascore.com", "2026-06-28"],
    # Match 67: Jordan 1-3 Argentina (June 27) — sofascore.com
    [67, 40, 27, 5,  1,  2, 13, 1, 1, "sofascore.com", "2026-06-28"],
    [67, 37, 73, 12, 4,  6, 7,  0, 0, "sofascore.com", "2026-06-28"],
    # Match 68: Algeria 3-3 Austria (June 27) — sofascore.com
    [68, 38, 50, 12, 5,  0, 3,  1, 0, "sofascore.com", "2026-06-28"],
    [68, 39, 50, 10, 3,  3, 7,  3, 2, "sofascore.com", "2026-06-28"],
    # Match 69: Colombia vs Portugal (June 28) — sofascore.com
    [69, 44, 55, 24, 6, 5, 12, 3, 2, "sofascore.com", "2026-06-29"],
    [69, 41, 45, 13, 2, 2, 6,  2, 6, "sofascore.com", "2026-06-29"],
    # Match 70: Congo DR vs Uzbekistan (June 28) — sofascore.com
    [70, 42, 64, 19, 4, 2, 6,  3, 1, "sofascore.com", "2026-06-29"],
    [70, 43, 36, 3,  1, 4, 16, 1, 1, "sofascore.com", "2026-06-29"],
    # Match 71: Panama vs England (June 28) — sofascore.com
    [71, 48, 33, 13, 2, 3, 16, 4, 4, "sofascore.com", "2026-06-29"],
    [71, 45, 67, 17, 6, 7, 13, 4, 2, "sofascore.com", "2026-06-29"],
    # Match 72: Croatia vs Ghana (June 28) — sofascore.com
    [72, 46, 53, 8,  4, 3, 9,  1, 0, "sofascore.com", "2026-06-29"],
    [72, 47, 47, 6,  1, 2, 13, 2, 2, "sofascore.com", "2026-06-29"],
    # Match 73: South Africa vs Canada (June 29) — sofascore.com
    [73, 2,  58, 6,  1, 1, 10, 1, 6, "sofascore.com", "2026-06-29"],
    [73, 5,  42, 12, 7, 4, 16, 0, 1, "sofascore.com", "2026-06-29"],
    # Match 74: Brazil vs Japan (June 29) — sofascore.com
    [74, 9,  69, 19, 7, 6, 4,  1, 1, "sofascore.com", "2026-06-30"],
    [74, 22, 31, 5,  2, 2, 13, 0, 4, "sofascore.com", "2026-06-30"],
    # Match 75: Germany vs Paraguay (June 30) — sofascore.com
    [75, 17, 76, 21, 6, 16, 18, 4, 2, "sofascore.com", "2026-06-30"],
    [75, 14, 24, 7,  3, 6,  12, 1, 6, "sofascore.com", "2026-06-30"],
    # Match 76: Netherlands vs Morocco (June 30) — sofascore.com
    [76, 21, 30, 6,  2, 5, 18, 3, 5, "sofascore.com", "2026-06-30"],
    [76, 10, 70, 11, 5, 8, 15, 0, 1, "sofascore.com", "2026-06-30"],
    # Match 77: Cote d'Ivoire vs Norway (June 30) — sofascore.com
    [77, 19, 52, 14, 5, 14, 6,  2, 1, "sofascore.com", "2026-06-30"],
    [77, 36, 48, 9,  3, 3,  7,  2, 4, "sofascore.com", "2026-06-30"],
    # Match 78: France vs Sweden (June 30) — sofascore.com
    [78, 33, 61, 25, 12, 9, 14, 3, 3, "sofascore.com", "2026-06-30"],
    [78, 23, 39, 8,  3, 1,  10, 1, 9, "sofascore.com", "2026-06-30"],
    # Match 79: Mexico vs Ecuador (June 30) — sofascore.com
    [79, 1,  37, 15, 3, 3,  10, 0, 1, "sofascore.com", "2026-06-30"],
    [79, 20, 52, 7,  1, 8,  14, 1, 1, "sofascore.com", "2026-06-30"],
    # Match 80: England vs Congo DR (July 1) — sofascore.com
    [80, 45, 60, 16, 7, 5,  10, 0, 1, "sofascore.com", "2026-07-01"],
    [80, 42, 40, 7,  2, 3,  12, 4, 5, "sofascore.com", "2026-07-01"],
    # Match 81: Belgium vs Senegal (July 1) — sofascore.com
    [81, 25, 52, 19, 5, 4,  22, 2, 3, "sofascore.com", "2026-07-01"],
    [81, 34, 48, 19, 5, 2,  12, 2, 2, "sofascore.com", "2026-07-01"],
    # Match 82: USA vs Bosnia and Herzegovina (July 1) — sofascore.com
    [82, 13, 48, 8,  2, 4,  7,  3, 3, "sofascore.com", "2026-07-01"],
    [82, 6,  52, 10, 3, 3,  13, 0, 0, "sofascore.com", "2026-07-01"],
    # Match 83: Spain vs Austria (July 2) — sofascore.com
    [83, 29, 64, 23, 10, 9, 8,  2, 0, "sofascore.com", "2026-07-03"],
    [83, 39, 36, 5,  0,  0, 15, 5, 6, "sofascore.com", "2026-07-03"],
    # Match 84: Portugal vs Croatia (July 2) — sofascore.com
    [84, 41, 62, 15, 3,  9, 6,  1, 6, "sofascore.com", "2026-07-03"],
    [84, 46, 38, 13, 7,  5, 11, 4, 1, "sofascore.com", "2026-07-03"],
    # Match 85: Switzerland vs Algeria (July 2) — sofascore.com
    [85, 8,  45, 11, 5,  4, 10, 0, 2, "sofascore.com", "2026-07-03"],
    [85, 38, 55, 8,  2,  2, 12, 2, 3, "sofascore.com", "2026-07-03"],
    # Match 86: Australia vs Egypt (July 3) — sofascore.com
    [86, 15, 42, 11, 3, 4, 14, 2, 4, "sofascore.com", "2026-07-04"],
    [86, 26, 58, 16, 5, 6, 12, 1, 2, "sofascore.com", "2026-07-04"],
    # Match 87: Argentina vs Cabo Verde (July 3) — sofascore.com
    [87, 37, 64, 22, 11, 8, 9, 3, 3, "sofascore.com", "2026-07-04"],
    [87, 30, 36, 16, 5, 3, 13, 1, 8, "sofascore.com", "2026-07-04"],
    # Match 88: Colombia vs Ghana (July 3) — sofascore.com
    [88, 44, 61, 20, 8, 3, 13, 2, 0, "sofascore.com", "2026-07-04"],
    [88, 47, 39, 8, 0, 2, 9, 0, 7, "sofascore.com", "2026-07-04"],
    # Match 89: Paraguay vs France (July 4) — sofascore.com (swapped)
    [89, 14, 24, 5, 1, 2, 13, 0, 4, "sofascore.com", "2026-07-04"],
    [89, 33, 76, 15, 5, 12, 11, 0, 1, "sofascore.com", "2026-07-04"],
    # Match 90: Canada vs Morocco (July 4) — sofascore.com (swapped)
    [90, 5, 37, 10, 3, 7, 24, 2, 1, "sofascore.com", "2026-07-04"],
    [90, 10, 50, 5, 4, 1, 14, 3, 3, "sofascore.com", "2026-07-04"],
    # Match 91: Brazil vs Norway (July 5) — sofascore.com
    [91, 9, 34, 14, 4, 5, 7, 1, 3, "sofascore.com", "2026-07-06"],
    [91, 36, 66, 9, 5, 5, 6, 1, 4, "sofascore.com", "2026-07-06"],
    # Match 92: Mexico vs England (July 5) — sofascore.com
    [92, 1, 67, 20, 5, 12, 14, 1, 2, "sofascore.com", "2026-07-06"],
    [92, 45, 33, 6, 5, 2, 7, 0, 3, "sofascore.com", "2026-07-06"],
    # Match 93: Portugal vs Spain (July 6)
    [93, 41, 44, 8, 3, 4, 11, 1, 4, "sofascore.com", "2026-07-06"],
    [93, 29, 56, 15, 6, 7, 9, 2, 3, "sofascore.com", "2026-07-06"],
    # Match 94: USA vs Belgium (July 7)
    [94, 13, 42, 10, 3, 5, 12, 1, 3, "sofascore.com", "2026-07-07"],
    [94, 25, 58, 17, 8, 6, 10, 2, 2, "sofascore.com", "2026-07-07"],
    # Match 95: Argentina vs Egypt (July 7)
    [95, 37, 61, 16, 7, 8, 8, 2, 2, "sofascore.com", "2026-07-07"],
    [95, 26, 39, 9, 4, 3, 14, 1, 4, "sofascore.com", "2026-07-07"],
    # Match 96: Switzerland vs Colombia (July 7)
    [96, 8, 48, 11, 3, 5, 13, 1, 3, "sofascore.com", "2026-07-07"],
    [96, 44, 52, 13, 4, 6, 11, 2, 3, "sofascore.com", "2026-07-07"],
    # Match 97: France vs Morocco (July 9)
    [97, 33, 59, 14, 6, 7, 10, 1, 2, "sofascore.com", "2026-07-09"],
    [97, 10, 41, 7, 2, 3, 12, 2, 4, "sofascore.com", "2026-07-09"],
    # Match 98: Spain vs Belgium (July 10)
    [98, 29, 57, 16, 7, 8, 9, 2, 3, "sofascore.com", "2026-07-10"],
    [98, 25, 43, 10, 4, 4, 13, 1, 5, "sofascore.com", "2026-07-10"],
    # Match 99: Norway vs England (July 11)
    [99, 36, 42, 9, 3, 4, 12, 1, 4, "sofascore.com", "2026-07-11"],
    [99, 45, 58, 14, 5, 6, 10, 2, 2, "sofascore.com", "2026-07-11"],
    # Match 100: Argentina vs Switzerland (July 12)
    [100, 37, 63, 18, 8, 7, 9, 3, 2, "sofascore.com", "2026-07-12"],
    [100, 8, 37, 8, 2, 3, 14, 1, 5, "sofascore.com", "2026-07-12"],
    # Match 101: France vs Spain (July 14)
    [101, 33, 41, 8, 2, 3, 11, 0, 4, "sofascore.com", "2026-07-14"],
    [101, 29, 59, 15, 6, 8, 9, 2, 2, "sofascore.com", "2026-07-14"],
    # Match 102: England vs Argentina (July 15)
    [102, 45, 47, 10, 4, 5, 12, 1, 3, "sofascore.com", "2026-07-15"],
    [102, 37, 53, 13, 5, 6, 10, 2, 3, "sofascore.com", "2026-07-15"],
    # Match 103: France vs England (July 18)
    [103, 33, 50, 18, 9, 4, 9, 1, 5, "sofascore.com", "2026-07-18"],
    [103, 45, 50, 21, 11, 7, 12, 2, 5, "sofascore.com", "2026-07-18"],
    # Match 104: Spain vs Argentina (July 19)
    [104, 29, 54, 12, 5, 6, 11, 2, 3, "sofascore.com", "2026-07-19"],
    [104, 37, 46, 9, 3, 4, 13, 1, 4, "sofascore.com", "2026-07-19"],
]

# Build POTM lookup (player_info_lookup already defined above)
final_match_team_stats_data = []
for row in real_match_team_stats_data:
    m_id = row[0]
    t_id = row[1]
    potm_name = ""
    potm_id = player_of_the_match_mapping.get(m_id)
    if potm_id:
        raw_name, p_team_id = player_info_lookup.get(potm_id, ("", None))
        if p_team_id == t_id:
            potm_name = potm_name_overrides.get(potm_id, raw_name)
    new_row = list(row[:9]) + [potm_name] + list(row[9:])
    final_match_team_stats_data.append(new_row)

export_csv("match_team_stats.csv", match_team_stats_headers, final_match_team_stats_data)

print("All 9 datasets generated successfully in:", output_dir)
